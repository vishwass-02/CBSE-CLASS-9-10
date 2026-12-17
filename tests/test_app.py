import io, os, sys, tempfile, time, zipfile
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]
os.environ["SST_DATA"] = tempfile.mkdtemp()
import pytest, paper_parser, app as A
from fastapi.testclient import TestClient
from make_papers import paper, scan, M38
c = TestClient(A.app, base_url="http://127.0.0.1:8010")

def wait():
    for _ in range(1200):
        if not c.get("/api/job").json()["running"]: return c.get("/api/job").json()
        time.sleep(.1)

EXPECT = {"1":"napoleon","2":"mazzini","3":"silk-routes","4":"print-reformation","5":"conquest","6A":"italy","6B":"cdm-limits","7A":"salt-march",
 "7B":"vienna","8":"rowlatt","9":"map-history","10":"soil-types","11":"farming-types","12":"mineral-occurrence","13":"project-tiger","14":"dams","15":"it-industry",
 "16":"farming-types","17A":"conventional-energy","17B":"soil-erosion","18":"rainwater","19":"map-geo","20":"belgium","21":"sri-lanka","22":"india-federal",
 "23":"communalism","24":"federal-features","25":"accountable","26":"caste","27A":"party-need","27B":"decentralisation","28":"gender","29":"income","30":"hdi",
 "31":"three-sectors","32":"money","33":"credit-terms","34":"mnc","35":"underemployment","36":"shg","37":"globalisation-factors","38A":"organised","38B":"formal-informal"}

def check(qs, floor):
    got = {q["qno"]: q for q in qs}
    assert set(got) == set(EXPECT), set(EXPECT) ^ set(got)
    for k, q in got.items(): assert q["marks"] == M38.get(int(k.rstrip("AB")), 1), k
    wrong = {k: (got[k]["topic"], t) for k, t in EXPECT.items() if got[k]["topic"] != t}
    assert len(wrong) <= floor, wrong

def test_text_paper():
    qs, note = paper_parser.parse_pdf(paper())
    check(qs, 0); assert note == ""
    assert not any("dFku" in q["text"] or "visually" in q["text"] for q in qs)

def test_scanned_paper():
    qs, note = paper_parser.parse_pdf(scan(paper()))
    check(qs, 2); assert note == "Read from a scan"

def test_starter_ranking():
    r = c.get("/api/questions").json()["results"]
    assert len(r) == 100 and [x["raw"] for x in r] == sorted([x["raw"] for x in r], reverse=True)
    assert all(0 <= x["score"] <= 100 and x["practice"] for x in r)

@pytest.mark.parametrize("text,ch,marks,n", [
 ("important questions from nationalism in india", ["Nationalism in India"], None, None),
 ("5 mark questions from federalism", ["Federalism"], 5, None),
 ("top 10 geography questions", [], None, 10), ("nationalism in Europe 3 marks", ["The Rise of Nationalism in Europe"], 3, None),
 ("money and credit", ["Money and Credit"], None, None)])
def test_typing(text, ch, marks, n):
    r = c.get("/api/questions", params={"q": text}).json()
    assert r["read"]["chapters"] == ch and r["read"]["marks"] == marks and r["results"]
    if n: assert len(r["results"]) == n and all(x["subject"] == "Geography" for x in r["results"])
    if marks: assert len(r["results"]) >= 3 and all(q["marks"] == marks for x in r["results"] for q in x["labels"] + x["questions"])

def test_word_search_and_left_out():
    assert c.get("/api/questions", params={"q": "satyagraha"}).json()["results"][0]["chapter"] in ("H2", "HM")
    assert "not in the 2027" in c.get("/api/questions", params={"q": "consumer rights"}).json()["note"]
    assert c.get("/api/questions", params={"q": "photosynthesis"}).json()["results"] == []

def test_upload_zip_fix_and_remove():
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("32-1-1.pdf", paper()); f.writestr("../evil.txt", "x"); f.writestr("32-1-2.pdf", paper())
    r = c.post("/api/upload", files={"file": ("Social.zip", z.getvalue())}, data={"year": 2025, "kind": "board"})
    assert r.status_code == 200; s = wait(); assert s["log"][0]["ok"], s
    o = c.get("/api/overview").json(); p = [x for x in o["papers"] if x["id"] == "board-2025"][0]
    assert p["n"] == 43                        # second identical set adds nothing
    top = c.get("/api/questions", params={"q": "federalism"}).json()["results"]
    q = [q for t in top for q in t["questions"]][0]
    assert c.post(f"/api/questions/{q['id']}", json={"topic": "caste"}).status_code == 200
    assert any(x["id"] == q["id"] for t in c.get("/api/questions", params={"chapter": "P3"}).json()["results"] for x in t["questions"])
    c.delete("/api/papers/board-2025"); assert "board-2025" not in [x["id"] for x in c.get("/api/overview").json()["papers"]]

def test_sample_replaces_starter_then_returns():
    c.post("/api/upload", files={"file": ("s.pdf", paper())}, data={"year": 2027, "kind": "sample"}); wait()
    f = lambda: [x for x in c.get("/api/overview").json()["papers"] if x["id"] == "sample-2027"][0]["starter"]
    assert f() == 0; c.delete("/api/papers/sample-2027"); assert f() == 1

def test_bad_file_keeps_everything():
    before = c.get("/api/overview").json()["papers"]
    for body in (b"hello", b"%PDF-1.4 broken"):
        c.post("/api/upload", files={"file": ("x.pdf", body)}, data={"year": 2027, "kind": "sample"}); assert not wait()["log"][0]["ok"]
    assert c.get("/api/overview").json()["papers"] == before

def test_fetch_offline_gives_link(monkeypatch):
    def boom(*a): raise OSError("no network")
    monkeypatch.setattr(A, "download", boom)
    c.post("/api/fetch", json={"ids": ["board-2025"]}); l = wait()["log"][0]
    assert not l["ok"] and l["url"].startswith("https://www.cbse.gov.in/")

def test_fetch_attaches_answers(monkeypatch):
    from reportlab.pdfgen import canvas
    b = io.BytesIO(); k = canvas.Canvas(b); y = 780
    for i in range(1, 39):
        k.drawString(50, y, str(i)); k.drawString(80, y, f"Model answer text for number {i}"); y -= 18
    k.save()
    monkeypatch.setattr(A, "download", lambda u, cap: b.getvalue() if "MS" in u else paper())
    c.post("/api/fetch", json={"ids": ["sample-2026"]}); assert wait()["log"][0]["ok"]
    r = c.get("/api/questions", params={"q": "nationalism in europe"}).json()["results"]
    assert any("Model answer" in (q["answer"] or "") for t in r for q in t["questions"])

def test_class9():
    r = c.get("/api/questions", params={"cls": 9}).json()["results"]
    assert len(r) > 70 and all(x["practice"] and x["topic"].startswith("n-") for x in r)
    assert 78 < sum(x["raw"] for x in r) < 82                       # one full paper
    q = c.get("/api/questions", params={"cls": 9, "q": "5 mark questions from democracy"}).json()
    assert q["read"]["chapters"] == ["Democracy"] and q["results"]
    assert all(x["part"] == 2 for x in c.get("/api/questions", params={"cls": 9, "part": 2}).json()["results"])
    assert not any(x["topic"].startswith("n-") for x in c.get("/api/questions").json()["results"])
    c.post("/api/upload", files={"file": ("s.pdf", paper())}, data={"year": 2026, "kind": "upload", "school": "Test", "cls": 9}); assert wait()["log"][0]["ok"]
    assert [p["cls"] for p in c.get("/api/overview", params={"cls": 9}).json()["papers"]] == [9]

def test_lessons():
    for cls in (9, 10):
        d = c.get("/api/lessons", params={"cls": cls}).json()
        for ch in c.get("/api/overview", params={"cls": cls}).json()["chapters"]:
            L = d["lessons"][ch["code"]]
            if not ch["board"]: continue
            if "map work" in ch["name"]: assert L["maps"]; continue
            assert len(L["one"]) >= 5 and L["three"] and L["five"], ch["name"]
            assert all(len(q["points"]) == q["marks"] and q["q"] for q in L["three"] + L["five"])
            assert len(L["case"]) == 2, ch["name"]
            for x in L["case"]:
                assert [p["marks"] for p in x["parts"]] == [1, 1, 2] and all(len(p["points"]) == p["marks"] for p in x["parts"])
                assert 40 <= len(x["text"].split()) <= 120
        for g in d["maps"]:
            assert all(0 < p[k] < 620 for p in g["places"] for k in ("x", "y", "bx", "by"))
    r = c.get("/api/questions").json()["results"]
    assert all(x["answer"]["points"] for x in r if not x["topic"].startswith("map-"))

def test_other_sites_blocked():
    assert c.post("/api/fetch", json={"ids": []}, headers={"origin": "https://evil.example"}).status_code == 403
    with pytest.raises(ValueError): A.download("https://evil.example/a.pdf", 10)
