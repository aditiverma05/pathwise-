from io import BytesIO

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import main
from glossary_agent import GlossaryError, assess_text, parse_and_validate, run_glossary_agent
from test_api import client, captured_prompts, _create_plan

QUOTE = "Photosynthesis converts light energy into chemical energy."
ITEM = {"term": "Photosynthesis", "meaning": "converts light energy into chemical energy", "evidence": QUOTE}


def pdf(text="", encrypted=False):
    writer = PdfWriter()
    page = writer.add_blank_page(612, 792)
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 72 700 Td ({text}) Tj ET".encode())
    page[NameObject("/Contents")] = stream
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): DictionaryObject({
            NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })})
    })
    if encrypted:
        writer.encrypt("fixture-only")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def upload(content):
    return [("files", ("lesson.pdf", content, "application/pdf"))]


def test_multipart_lifecycle(client, monkeypatch):
    plan = _create_plan(client)
    root = "/api/plans/" + plan["id"]
    path = root + "/glossary"
    assert client.get(path).json() is None
    monkeypatch.setattr(main, "call_llm", lambda prompt, **kwargs: {"terms": [ITEM]})
    res = client.post(path, files=upload(pdf((QUOTE + " ") * 5)))
    assert res.status_code == 201, res.text
    saved = res.json()
    assert saved["terms"] == [{**ITEM, "page": 1, "source_file": "lesson.pdf"}]
    assert client.get(path).json() == saved

    monkeypatch.setattr(main, "call_llm", lambda *a, **k: {"wrong": []})
    assert client.post(path, files=upload(pdf((QUOTE + " ") * 5))).json()["detail"]["code"] == "bad_llm_output"
    assert client.get(path).json() == saved
    token = client.post(root + "/share").json()["token"]
    assert "glossary" not in client.get("/api/shared/" + token).json()
    assert client.delete(path).status_code == 200
    assert client.get(path).json() is None


def test_ownership(client):
    path = "/api/plans/" + _create_plan(client)["id"] + "/glossary"
    client.post("/api/auth/logout")
    assert client.get(path).status_code == 401
    client.post("/api/auth/register", json={"email": "other-glossary@example.test", "password": "test-only-password"})
    assert client.get(path).status_code == 404
    assert client.post(path, files=upload(pdf())).status_code == 404
    assert client.delete(path).status_code == 404


@pytest.mark.parametrize("files,code", [
    ([], "file_count"),
    ([("a.pdf", b"")] * 4, "file_count"),
    ([("a.pdf", b"x" * (5 * 1024**2 + 1))], "file_too_large"),
    ([("a.pdf", b"plain text")], "not_pdf"),
    ([("a.pdf", b"%PDF-broken")], "unreadable_pdf"),
    ([("locked.pdf", pdf(encrypted=True))], "encrypted_pdf"),
    ([("blank.pdf", pdf())], "weak_pdf_text"),
])
def test_invalid_uploads_never_call_llm(files, code):
    with pytest.raises(GlossaryError) as exc:
        run_glossary_agent(files, lambda _: pytest.fail("unexpected provider call"))
    assert exc.value.detail["code"] == code


def test_grounding_skip_truncation_and_retry(monkeypatch):
    def extract(content, _):
        if not content:
            raise GlossaryError(400, "unreadable_pdf", "This PDF could not be read.")
        return ["", QUOTE + " " + "x" * 24000 + " END_MARKER"]
    monkeypatch.setattr("glossary_agent.extract_pdf_text", extract)
    prompts = []
    def model(prompt):
        prompts.append(prompt)
        assert "END_MARKER" not in prompt
        if len(prompts) == 1:
            return "invalid JSON"
        return {"terms": [ITEM, {**ITEM, "term": "photosynthesis"},
                          {"term": "light", "meaning": "invented", "evidence": QUOTE}]}
    result = run_glossary_agent([("bad.pdf", b""), ("lesson.pdf", b"ok")], model)
    assert len(prompts) == 2 and "Correction" in prompts[1]
    assert result["truncated"] and result["dropped_count"] == 2
    assert result["terms"][0]["page"] == 2 and result["skipped_files"][0]["filename"] == "bad.pdf"


@pytest.mark.parametrize("terms,code", [([], "no_terms_found"), ([{**ITEM, "evidence": "invented"}], "no_grounded_terms")])
def test_empty_and_ungrounded(terms, code):
    with pytest.raises(GlossaryError) as exc:
        run_glossary_agent([("lesson.pdf", pdf((QUOTE + " ") * 5))], lambda _: {"terms": terms})
    assert exc.value.detail["code"] == code


def test_boundaries():
    assert assess_text(["a" * 199]) == (199, False)
    assert assess_text(["a" * 200]) == (200, True)
    terms, dropped = parse_and_validate({"terms": [
        {"term": str(i), "meaning": "word " * 31, "evidence": "x" * 200} for i in range(26)
    ]})
    assert len(terms) == 25 and dropped == 1
    assert len(terms[0]["meaning"].split()) == 30 and terms[0]["meaning"].endswith("…")


def test_provider_failure_and_quota_preserve_glossary(client, monkeypatch):
    path = "/api/plans/" + _create_plan(client)["id"] + "/glossary"
    files = upload(pdf((QUOTE + " ") * 5))
    monkeypatch.setattr(main, "call_llm", lambda *a, **k: {"terms": [ITEM]})
    initial = client.post(path, files=files).json()

    def unavailable(*args, **kwargs):
        raise RuntimeError("private provider diagnostics")

    monkeypatch.setattr(main, "call_llm", unavailable)
    failure = client.post(path, files=files)
    assert failure.status_code == 502
    assert failure.json()["detail"]["code"] == "llm_unavailable"
    assert "private provider diagnostics" not in failure.text
    monkeypatch.setenv("AI_CALLS_PER_HOUR", "1")
    quota = client.post(path, files=files)
    assert quota.status_code == 429 and "Retry-After" in quota.headers
    assert client.get(path).json() == initial

def test_pdf_plan_uses_source_and_keeps_it_private(client, captured_prompts):
    import json

    settings = json.dumps({"weeks": 3, "level": "easy"})
    source = pdf((QUOTE + " ") * 5)
    path = "/api/plans/from-pdf"
    response = client.post(path, files=[*upload(source), ("settings", (None, settings))])
    assert response.status_code == 201, response.text
    plan = response.json()
    assert plan["topic"] == "Uploaded study materials"
    assert plan["pdf_sources"]["sources"][0]["filename"] == "lesson.pdf"
    assert "pdf_source_text" not in plan and "answer" not in plan["weeks"][0]["quiz"][0]
    assert QUOTE in captured_prompts[-1]
    url = "/api/plans/" + plan["id"]
    assert client.post(url + "/adapt", json={"completed_week": 1, "score": 75, "feedback": "just_right"}).status_code == 200
    assert QUOTE in captured_prompts[-1]
    assert QUOTE not in client.get("/api/account/export").text


def test_pdf_plan_rejects_blank_before_calling_model(client, captured_prompts):
    response = client.post("/api/plans/from-pdf", files=[
        *upload(pdf()), ("settings", (None, '{"weeks":3,"level":"easy"}')),
    ])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "weak_pdf_text"
    assert not captured_prompts
