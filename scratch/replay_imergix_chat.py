"""Throwaway replay of chat turns against imergix. Read-only of app code; writes
throwaway conversations/tickets via the real pipeline.

Run inside the app container:
  python /code/scratch/replay_imergix_chat.py
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlmodel import Session, col, select

from app.db.database import engine
from app.db.models import (
    Business,
    Conversation,
    Document,
    DocumentChunk,
    DocumentStatus,
    HandoffStatus,
    HandoffTicket,
    Message,
    MessageRole,
)
from app.services.rag import generation as generation_mod
from app.services.rag import pipeline as pipeline_mod
from app.services.rag import router as router_mod
from app.services.rag.pipeline import run_turn
from app.services.rag.schemas import ChatTurn, Route
from app.services.tickets import record_ticket
from app.services.retrieval import RetrievedChunk, retrieve_chunks

TARGET_POLICY = """
Quiet ticket on genuine business/overview miss (none), human request, or frustrated.
Never for greetings, small talk, off-topic, full, or partial.
"""


@dataclass
class CallLog:
    router: int = 0
    retrieve: int = 0
    generate_grounded: int = 0
    generate_conversation: int = 0
    generate_decline: int = 0
    raw_router: Route | None = None
    router_prompt: str | None = None
    grounded_prompt: str | None = None
    grounded_result: Any = None
    retrieve_raw_count: int = 0
    retrieve_scores: list[float] = field(default_factory=list)
    chunk_previews: list[str] = field(default_factory=list)


def policy_verdict(
    message: str,
    intent: str | None,
    mode: str,
    handoff_created: bool,
    *,
    offered_connect: bool = False,
) -> str:
    """OK / WRONG against the target policy (not current code policy)."""
    text = message.strip().lower()
    explicit_human = intent == "human_request" or any(
        p in text
        for p in (
            "talk to a human",
            "kisi insan se baat",
            "connect me",
            "call me back",
        )
    )
    accept_offer = offered_connect and text in {
        "yes",
        "yes please",
        "yes, please",
        "yeah",
        "yep",
        "sure",
        "ok",
        "okay",
    }

    miss = intent in {"business", "overview"} and mode == "handoff"
    should_ticket = explicit_human or accept_offer or miss
    if should_ticket:
        if mode == "handoff":
            return "OK"
        return "WRONG"
    if handoff_created:
        return "WRONG"
    if mode == "handoff":
        return "WRONG"
    greetings = {"hi there", "hello", "aoa", "thanks", "thank you"}
    if text in greetings and mode == "conversation":
        return "OK"
    if "n8n" in text and mode == "out_of_scope":
        return "OK"
    if mode in ("grounded", "partial", "conversation", "out_of_scope"):
        return "OK"
    return "WRONG"


def inspect_corpus(db: Session, business: Business) -> None:
    print("=== CORPUS ===")
    print(f"business={business.name!r} id={business.id}")
    print(f"description={business.description!r}")
    docs = db.exec(select(Document).where(Document.business_id == business.id)).all()
    print(f"documents={len(docs)}")
    for doc in docs:
        chunks = db.exec(
            select(DocumentChunk).where(DocumentChunk.document_id == doc.id)
        ).all()
        embedded = sum(1 for c in chunks if c.chunk_embedding is not None)
        print(
            f"  status={doc.status} filename={doc.filename!r} "
            f"chunks={len(chunks)} embedded={embedded}"
        )
        for c in sorted(chunks, key=lambda x: x.chunk_index):
            print(f"    [{c.chunk_index}] {c.chunk_text[:120]!r}")

    # What retrieval returns today vs ignoring PROCESSED
    for q in [
        "can I get more info about your bussiness",
        "what does your business do?",
        "what are your services?",
    ]:
        hits = retrieve_chunks(db, business_id=business.id, question=q, top_k=5)
        print(f"retrieve({q!r}) -> {len(hits)} chunks (PROCESSED filter on)")
        for h in hits:
            print(f"  score={h.similarity:.4f} {h.chunk.chunk_text[:80]!r}")

    # Bypass status filter manually
    from app.services.embeddings import embed_text
    from app.db.models import Document as Doc

    q = "what does your business do?"
    vec = embed_text(q)
    distance = DocumentChunk.chunk_embedding.cosine_distance(vec)
    rows = db.exec(
        select(DocumentChunk, distance.label("distance"))
        .join(Doc, Doc.id == DocumentChunk.document_id)
        .where(
            DocumentChunk.business_id == business.id,
            col(DocumentChunk.chunk_embedding).is_not(None),
        )
        .order_by(distance)
        .limit(5)
    ).all()
    print(f"\nBypass status filter for {q!r}: {len(rows)} hits")
    for chunk, dist in rows:
        parent = db.get(Document, chunk.document_id)
        print(
            f"  status={parent.status if parent else None} "
            f"sim={1 - float(dist):.4f} text={chunk.chunk_text[:100]!r}"
        )
    print()


def history_from_db(db: Session, conversation_id: UUID) -> list[ChatTurn]:
    rows = db.exec(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(col(Message.created_at).desc(), col(Message.id).desc())
        .limit(6)
    ).all()
    turns: list[ChatTurn] = []
    for row in reversed(rows):
        if row.role == MessageRole.SYSTEM:
            continue
        role = "user" if row.role == MessageRole.USER else "assistant"
        turns.append(ChatTurn(role=role, content=row.content))
    return turns


def open_ticket(db: Session, conversation_id: UUID) -> HandoffTicket | None:
    return db.exec(
        select(HandoffTicket).where(
            HandoffTicket.conversation_id == conversation_id,
            HandoffTicket.status == HandoffStatus.OPEN,
        )
    ).first()


def instrument(log: CallLog):
    real_route = router_mod.route_message
    real_retrieve = pipeline_mod.retrieve_chunks
    real_grounded = pipeline_mod.generate_from_chunks
    real_conv = pipeline_mod.generate_conversation_reply
    real_decline = pipeline_mod.generate_decline_reply
    real_build = generation_mod.build_context

    def route_message(business_name, business_description, history, question):
        log.router += 1
        description = (business_description or "").strip() or "No description was provided."
        log.router_prompt = (
            f"Business name: {business_name}\n"
            f"Business description: <<<\n{description}\n>>>\n\n"
            f"Recent messages:\n{router_mod._history_block(history)}\n\n"
            f"Current message:\n<<<\n{question.strip()}\n>>>"
        )
        # Capture raw LLM parse when quick path is skipped
        quick = router_mod.quick_intent(question)
        if quick is not None:
            route = Route(intent=quick, standalone_query=question.strip())
            log.raw_router = route
            return route, None
        route, model = real_route(business_name, business_description, history, question)
        log.raw_router = route
        return route, model

    def retrieve(db, business_id, question, top_k=5):
        log.retrieve += 1
        rows = real_retrieve(db, business_id=business_id, question=question, top_k=top_k)
        log.retrieve_raw_count = len(rows)
        log.retrieve_scores = [round(r.similarity, 4) for r in rows]
        log.chunk_previews = [r.chunk.chunk_text[:100] for r in rows]
        return rows

    def grounded(question, results, **kwargs):
        log.generate_grounded += 1
        log.grounded_prompt = (
            f"Context:\n{real_build(results)}\n\nCustomer question:\n{question.strip()}"
        )
        out = real_grounded(question, results, **kwargs)
        log.grounded_result = out
        return out

    def conv(*args, **kwargs):
        log.generate_conversation += 1
        return real_conv(*args, **kwargs)

    def decline(*args, **kwargs):
        log.generate_decline += 1
        return real_decline(*args, **kwargs)

    pipeline_mod.route_message = route_message
    pipeline_mod.retrieve_chunks = retrieve
    pipeline_mod.generate_from_chunks = grounded
    pipeline_mod.generate_conversation_reply = conv
    pipeline_mod.generate_decline_reply = decline
    return (
        real_route,
        real_retrieve,
        real_grounded,
        real_conv,
        real_decline,
    )


def restore(orig):
    (
        real_route,
        real_retrieve,
        real_grounded,
        real_conv,
        real_decline,
    ) = orig
    pipeline_mod.route_message = real_route
    pipeline_mod.retrieve_chunks = real_retrieve
    pipeline_mod.generate_from_chunks = real_grounded
    pipeline_mod.generate_conversation_reply = real_conv
    pipeline_mod.generate_decline_reply = real_decline


def persist_like_api(
    db: Session,
    business: Business,
    conversation: Conversation,
    question: str,
    history: list[ChatTurn],
    existing: HandoffTicket | None,
    result,
) -> dict[str, Any]:
    user_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=question,
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    assistant_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=result.answer,
        trace=result.trace,
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    ticket = None
    created = False
    topic = None
    if result.create_ticket and result.reason is not None:
        outcome = record_ticket(
            db,
            business_id=business.id,
            conversation_id=conversation.id,
            message_id=user_message.id,
            question=question,
            reason=result.reason,
            summary=result.summary,
        )
        ticket = outcome.ticket
        created = outcome.created
        topic = outcome.topic
    elif existing is not None and result.mode == "handoff":
        ticket = existing
        topic = existing.topic

    return {
        "answer": result.answer,
        "mode": result.mode,
        "conversation_id": str(conversation.id),
        "message_id": str(assistant_message.id),
        "sources": result.sources,
        "handoff_created": created,
        "ticket_created": created,
        "ticket_topic": topic,
        "ticket_id": str(ticket.id) if ticket else None,
        "handoff_reason": result.reason.value if result.reason else None,
        "create_ticket_flag": result.create_ticket,
        "trace": result.trace,
    }


def run_one(
    db: Session,
    business: Business,
    conversation: Conversation | None,
    question: str,
    *,
    offered_connect: bool = False,
    label: str = "",
) -> dict[str, Any]:
    if conversation is None:
        conversation = Conversation(business_id=business.id)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    history = history_from_db(db, conversation.id)
    existing = open_ticket(db, conversation.id)
    prior_misses = 0
    assistants = db.exec(
        select(Message)
        .where(
            Message.conversation_id == conversation.id,
            Message.role == MessageRole.ASSISTANT,
        )
        .order_by(col(Message.created_at).desc(), col(Message.id).desc())
    ).all()
    for row in assistants:
        trace = row.trace or {}
        if trace.get("intent") in ("business", "overview") and trace.get("answerability") == "none":
            prior_misses += 1
            continue
        break
    log = CallLog()
    orig = instrument(log)
    t0 = time.perf_counter()
    try:
        result = run_turn(
            db,
            business,
            history,
            question,
            top_k=5,
            has_open_ticket=existing is not None,
            prior_misses=prior_misses,
        )
        payload = persist_like_api(
            db, business, conversation, question, history, existing, result
        )
    finally:
        restore(orig)
    latency_ms = round((time.perf_counter() - t0) * 1000, 1)

    intent = (payload.get("trace") or {}).get("intent")
    standalone = (payload.get("trace") or {}).get("standalone_query")
    answerability = (payload.get("trace") or {}).get("answerability")
    citations = [
        s.get("chunk_id") for s in (payload.get("sources") or [])
    ]
    llm_calls = (
        f"router={log.router} retrieve={log.retrieve} "
        f"grounded={log.generate_grounded} conv={log.generate_conversation} "
        f"decline={log.generate_decline}"
    )
    verdict = policy_verdict(
        question,
        intent,
        payload["mode"],
        payload["handoff_created"],
        offered_connect=offered_connect,
    )
    # For human_request reuse of open ticket, handoff_created may be False — still OK
    if intent == "human_request" and payload["mode"] == "handoff" and payload["ticket_id"]:
        verdict = "OK"

    row = {
        "label": label,
        "message": question,
        "conversation_id": str(conversation.id),
        "history_len_before": len(history),
        "router_intent": intent,
        "raw_router": log.raw_router.model_dump() if log.raw_router else None,
        "standalone_query": standalone,
        "chunks": len((payload.get("trace") or {}).get("chunks") or []),
        "scores": (payload.get("trace") or {}).get("chunks") or [],
        "retrieve_scores": log.retrieve_scores,
        "chunk_previews": log.chunk_previews,
        "answerability": answerability,
        "citations": citations,
        "final_mode": payload["mode"],
        "handoff_created": payload["handoff_created"],
        "ticket_created": payload["ticket_created"],
        "ticket_topic": payload.get("ticket_topic"),
        "ticket_id": payload["ticket_id"],
        "handoff_reason": payload["handoff_reason"],
        "create_ticket_flag": payload["create_ticket_flag"],
        "latency_ms": latency_ms,
        "llm_calls": llm_calls,
        "answer": payload["answer"][:160],
        "verdict": verdict,
        "router_prompt": log.router_prompt,
        "grounded_prompt": log.grounded_prompt,
        "grounded_result": (
            {
                "answerability": log.grounded_result.answerability,
                "answer": log.grounded_result.answer,
                "citations": log.grounded_result.citations,
                "missing": log.grounded_result.missing,
            }
            if log.grounded_result
            else None
        ),
        "existing_ticket_before": str(existing.id) if existing else None,
    }
    return row


def print_row(row: dict[str, Any]) -> None:
    print(
        f"| {row['verdict']:5} | {row['label'][:28]:28} | {row['message'][:40]:40} | "
        f"{row['router_intent']!s:14} | {str(row['standalone_query'])[:36]:36} | "
        f"{row['chunks']:2} | {row['retrieve_scores']!s:20} | {row['answerability']!s:6} | "
        f"{row['final_mode']:12} | {str(row.get('ticket_created', row['handoff_created'])):5} | "
        f"{str(row['ticket_id'])[:8]!s:8} | {row['latency_ms']:7} | {row['llm_calls']} |"
    )


def main() -> None:
    messages_new = [
        "hi there",
        "hello",
        "aoa",
        "thanks",
        "perfect!",
        "ok",
        "lol",
        "can I get more info about your bussiness",
        "what does your business do?",
        "what are your services?",
        "what services are you offering?",
        "how can I book a service?",
        "do you deliver to Lahore?",
        "tell me about n8n",
        "I want to talk to a human",
        "kisi insan se baat karni hai",
    ]

    with Session(engine) as db:
        business = db.exec(
            select(Business).where(col(Business.name).ilike("%imergix%"))
        ).one()
        inspect_corpus(db, business)

        rows: list[dict[str, Any]] = []

        print("=== NEW CONVERSATION EACH MESSAGE ===")
        print(
            "| verdict | label | message | intent | standalone | n | scores | "
            "ans | mode | created | ticket | latency | llm |"
        )
        for msg in messages_new:
            row = run_one(db, business, None, msg, label="new")
            rows.append(row)
            print_row(row)
            print(f"  answer: {row['answer']!r}")
            if row["router_prompt"] and row["router_intent"] not in (
                "conversation",
            ) or (row["raw_router"] and row["router_intent"] != "conversation"):
                if row["raw_router"]:
                    print(f"  raw_router: {row['raw_router']}")

        print("\n=== FOLLOW-UP IN ONE CONVERSATION ===")
        conv = Conversation(business_id=business.id)
        db.add(conv)
        db.commit()
        db.refresh(conv)
        followups = [
            "hi there",
            "hello",
            "aoa",
            "thanks",
            "perfect!",
            "ok",
            "lol",
            "can I get more info about your bussiness",
            "what does your business do?",
            "what are your services?",
            "do you deliver to Lahore?",
            "tell me about n8n",
            "I want to talk to a human",
            # after open ticket, another human request
            "kisi insan se baat karni hai",
        ]
        for msg in followups:
            row = run_one(db, business, conv, msg, label="followup")
            rows.append(row)
            print_row(row)
            print(f"  answer: {row['answer']!r}")
            print(
                f"  existing_before={row['existing_ticket_before']} "
                f"created={row['handoff_created']} ticket={row['ticket_id']} "
                f"mode={row['final_mode']} reason={row['handoff_reason']}"
            )

        # Offer-accept scenario: force a partial-style offer by using a business miss
        # then "yes please". Current code creates ticket on miss, so we also test
        # after out_of_scope / partial if we can. Simulate offer pending by
        # appending an assistant message that offered connect, then "yes please".
        print("\n=== YES PLEASE AFTER OFFER (synthetic history) ===")
        conv2 = Conversation(business_id=business.id)
        db.add(conv2)
        db.commit()
        db.refresh(conv2)
        # Seed: user asked something missing; assistant offered (no ticket in target policy,
        # but we'll seed the offer text regardless)
        db.add(
            Message(
                conversation_id=conv2.id,
                role=MessageRole.USER,
                content="do you deliver to Lahore?",
            )
        )
        db.add(
            Message(
                conversation_id=conv2.id,
                role=MessageRole.ASSISTANT,
                content=(
                    "I don't have this information in my documents. "
                    "I can connect you to the team if you'd like."
                ),
                trace={"mode": "partial", "intent": "business", "answerability": "none"},
            )
        )
        db.commit()
        row = run_one(
            db,
            business,
            conv2,
            "yes please",
            offered_connect=True,
            label="accept-offer",
        )
        rows.append(row)
        print_row(row)
        print(f"  answer: {row['answer']!r}")
        print(f"  raw_router: {row['raw_router']}")
        print(f"  history_len_before={row['history_len_before']}")
        if row["router_prompt"]:
            print("  router_prompt:\n", row["router_prompt"][:800])

        # Greeting after open ticket: does response re-attach ticket_id?
        print("\n=== GREETING AFTER OPEN TICKET (ticket re-attach check) ===")
        conv3 = Conversation(business_id=business.id)
        db.add(conv3)
        db.commit()
        db.refresh(conv3)
        first = run_one(db, business, conv3, "I want to talk to a human", label="seed-human")
        rows.append(first)
        print_row(first)
        second = run_one(db, business, conv3, "hi there", label="greet-after-ticket")
        rows.append(second)
        print_row(second)
        print(
            f"  After greeting: mode={second['final_mode']} "
            f"handoff_created={second['handoff_created']} "
            f"ticket_id={second['ticket_id']} "
            f"(existing_before={second['existing_ticket_before']})"
        )

        # Broad question detail dump
        print("\n=== BROAD QUESTION DETAIL ===")
        for msg in [
            "can I get more info about your bussiness",
            "what does your business do?",
        ]:
            row = run_one(db, business, None, msg, label="detail")
            rows.append(row)
            print(f"message={msg!r}")
            print(f"  intent={row['router_intent']} standalone={row['standalone_query']!r}")
            print(f"  chunks={row['chunks']} scores={row['scores']}")
            print(f"  answerability={row['answerability']} mode={row['final_mode']}")
            print(f"  grounded_prompt={row['grounded_prompt']!r}")
            print(f"  grounded_result={row['grounded_result']!r}")
            print(f"  answer={row['answer']!r}")
            if row["router_prompt"]:
                print("  router saw business name+desc:")
                print(row["router_prompt"].split("Recent messages:")[0])

        out_path = "/code/scratch/replay_imergix_results.json"
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, indent=2, default=str)
        print(f"\nWrote {out_path} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
