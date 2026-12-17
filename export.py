"""Builds public/, a read-only copy of the site for the web (used by Vercel).

It holds the ranking, where each topic was asked, and this app's own practice questions. The text of
the papers is left out on purpose: it belongs to CBSE and the other publishers, so the page links to
their files instead. Run `python export.py` after importing papers, then commit public/.
"""
import json, re, shutil
from app import db, ranked_topics, overview, ROOT, FILLER, SUBJECT_WORDS
from syllabus import CHAPTERS, TOPICS
import lessons, paper_parser


def asked_rows(c, cls):
    out = {}
    for r in c.execute("""SELECT q.topic, q.marks, q.type, q.qno, q.setname, p.title, p.url, p.year, p.kind, p.id pid FROM questions q
            JOIN papers p ON p.id=q.paper WHERE q.topic IS NOT NULL AND q.excluded=0 AND q.conf>0.2 AND p.cls=? AND p.kind!='upload'
            ORDER BY p.kind='board' DESC, p.year DESC, q.setname, q.id""", (cls,)):
        m = re.search(r"32[-_](\d)[-_](\d)", r["setname"])
        where = f"set 32/{m[1]}/{m[2]}" if m else ""
        if m2 := re.search(r"(?:Paper|Test)-(\d+)$", r["setname"]):
            where = ("paper " if "Sample" in r["setname"] else "test ") + m2[1]
        row = dict(marks=r["marks"], type=r["type"], qno=r["qno"], year=r["year"], kind=r["kind"], title=r["title"], url=r["url"], where=where)
        topics = {"map-history", "map-geo"} if r["topic"].startswith("map-") and r["marks"] == 5 else {r["topic"]}
        for t in topics:
            out.setdefault(t, []).append(row)
    return out


def build():
    data = dict(filler=sorted(FILLER), subject_words=SUBJECT_WORDS, classes={})
    with db() as c:
        if c.execute("SELECT COUNT(*) FROM papers WHERE kind='upload'").fetchone()[0]:
            print("Note: your uploaded papers shape the order, but are not listed on the public page.")
        for cls in (10, 9):
            asked, topics = asked_rows(c, cls), ranked_topics(c, cls)
            for t in topics:
                usual = TOPICS[t["topic"]]["marks"]
                t.pop("raw")
                model = lessons.ANSWERS.get(t["topic"])
                if model:
                    t.update(practice=model["q"], answer=model)
                t.update(questions=[], labels=asked.get(t["topic"], []), keywords=TOPICS[t["topic"]]["keywords"], usual=usual,
                         usual_type="map" if "map-" in t["topic"] else paper_parser.qtype("", usual))
            o = overview(cls)
            papers = [dict(id=p["id"], title=p["title"], n=p["n"], sets=p["sets"], url=p["url"], starter=p["starter"]) for p in o["papers"] if p["kind"] != "upload"]
            chapters = [dict(ch, names=sorted({CHAPTERS[ch["code"]]["name"].lower(), *CHAPTERS[ch["code"]]["names"]})) for ch in o["chapters"]]
            data["classes"][cls] = dict(lessons=lessons.build(cls, [t["topic"] for t in topics]), topics=topics, overview=dict(subjects=o["subjects"], chapters=chapters, topics=[], papers=papers,
                                        sources=[], to_check=0, exam_year=o["exam_year"], test=o["test"], cls=cls))
    out = ROOT / "public"
    (out / "static").mkdir(parents=True, exist_ok=True)
    for f in ("app.js", "style.css", "anek.woff2", "anek-LICENSE.txt", "hosted.js"):
        shutil.copy(ROOT / "static" / f, out / "static" / f)
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    html = html.replace("<body>", '<body class="hosted">').replace('<script src="/static/app.js">', '<script src="/static/hosted.js"></script>\n<script src="/static/app.js">')
    (out / "index.html").write_text(html, encoding="utf-8")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (out / "data.json").write_text(text, encoding="utf-8")
    print(f"public/ is ready: {len(text) // 1024} KB of data")


if __name__ == "__main__":
    build()
