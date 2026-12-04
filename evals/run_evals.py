import json
import re
import sys
from pathlib import Path
from uuid import UUID

# Run from the project root:  python -m evals.run_evals <business_id>
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlmodel import Session

from app.api.chat import FALLBACK_ANSWER
from app.db.database import engine
from app.services.chat import generate_answer
from app.services.retrieval import retrieve_chunks

QUESTIONS_FILE = Path(__file__).parent / "questions.json"
TOP_K = 5

def has_citation(answer: str) -> bool:
    return re.search(r"\[\d+\]", answer) is not None


def run(business_id: UUID) -> None:
    cases = json.loads(QUESTIONS_FILE.read_text())
    retrieval_hits = 0
    answerable_total = 0
    answer_pass = 0
    fallback_pass = 0
    unanswerable_total = 0

    with Session(engine) as db:
      for i, case in enumerate(cases, start=1):
        question = case["question"]
        results = retrieve_chunks(db, business_id=business_id, question=question, top_k=TOP_K)
        top_similarity = round(results[0].similarity, 3) if results else 0.0

        if case["answerable"]:
            answerable_total += 1
            # --- Retrieval layer: is the right chunk in the top-k?
            phrase = case["expected_chunk_contains"].lower()
            hit = any(phrase in r.chunk.chunk_text.lower() for r in results)
            retrieval_hits += 1 if hit else 0

            # --- Answer layer
            answer = generate_answer(question, results) if results else FALLBACK_ANSWER
            keywords_ok = all(kw.lower() in answer.lower() for kw in case["expected_keywords"])
            ok = answer != FALLBACK_ANSWER and keywords_ok and has_citation(answer)
            answer_pass += 1 if ok else 0
            print(f"[{i}] {'PASS' if ok else 'FAIL'} retrieval_hit={hit} sim={top_similarity} Q: {question}")
            if not ok:
                print(f"     keywords_ok={keywords_ok} citation={has_citation(answer)} answer: {answer[:150]}")
        else:
            unanswerable_total += 1
            answer = generate_answer(question, results) if results else FALLBACK_ANSWER
            ok = answer == FALLBACK_ANSWER
            fallback_pass += 1 if ok else 0
            print(f"[{i}] {'PASS' if ok else 'FAIL'} expected_fallback sim={top_similarity} Q: {question}")
            if not ok:
                print(f"     model answered instead of falling back: {answer[:150]}")

      print()
      print(f"Retrieval hit rate : {retrieval_hits}/{answerable_total}")
      print(f"Answer pass rate   : {answer_pass}/{answerable_total}")
      print(f"Fallback pass rate : {fallback_pass}/{unanswerable_total}")


if __name__ == "__main__":
    run(UUID(sys.argv[1]))