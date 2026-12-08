from app.services.rag.answer_stream import GroundedDeltaParser


def _push(chunks: list[str]) -> str:
    parser = GroundedDeltaParser()
    shown = ""
    for chunk in chunks:
        shown += parser.push(chunk)
    return shown


def test_answer_streams_after_answerability_is_known() -> None:
    raw = (
        '{"answerability":"full","answer":"Five coins.","citations":[1],"missing":""}'
    )
    assert _push([raw[:20], raw[20:40], raw[40:]]) == "Five coins."


def test_none_answerability_hides_the_answer_text() -> None:
    raw = '{"answerability":"none","answer":"Guess.","citations":[],"missing":"price"}'
    assert _push([raw]) == ""


def test_answer_escapes_and_split_unicode() -> None:
    raw = '{"answerability":"partial","answer":"Line\\none \\"quoted\\" \\u00e9","citations":[],"missing":"tax"}'
    shown = _push([raw[:48], raw[48:52], raw[52:]])
    assert shown == 'Line\none "quoted" é'


def test_answer_before_answerability_waits_to_release() -> None:
    parser = GroundedDeltaParser()
    early = parser.push('{"answer":"Held')
    assert early == ""
    later = parser.push('","answerability":"full","citations":[],"missing":""}')
    assert later == "Held"
