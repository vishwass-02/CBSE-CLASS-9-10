"""Class 10 Social Science priority questions. Runs only on this computer: python app.py"""
from concurrent.futures import ThreadPoolExecutor
import io, os, re, sqlite3, threading, zipfile, webbrowser, traceback
from pathlib import Path
from urllib.parse import urlparse
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import starter, ranker, paper_parser, lessons
from sources import SOURCES, BY_ID, ALLOWED_HOSTS
from syllabus import CHAPTERS, TOPICS, SUBJECTS, CURRICULUM

ROOT = Path(__file__).parent
DATA = Path(os.environ.get("SST_DATA", ROOT / "data"))
DATA.mkdir(exist_ok=True)
paper_parser.CACHE = str(DATA / "reading")
EXAM_YEAR, PORT = 2027, 8010
SETS_PER_ZIP = 5             # sets of one exam share most questions, so a few are enough
MAX_PDF, MAX_ZIP = 40 * 2**20, 200 * 2**20
lock = threading.Lock()
job = {"running": False, "message": "", "log": []}


def db():
    c = sqlite3.connect(DATA / "papers.db", timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def setup():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS papers(id TEXT PRIMARY KEY, title TEXT, year INT, kind TEXT, url TEXT,
            starter INT DEFAULT 0, note TEXT DEFAULT '', school TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY, paper TEXT REFERENCES papers(id) ON DELETE CASCADE,
            setname TEXT, qno TEXT, text TEXT, marks INT, type TEXT, topic TEXT, conf REAL, excluded INT DEFAULT 0,
            checked INT DEFAULT 0, answer TEXT);
        CREATE TABLE IF NOT EXISTS done(topic TEXT PRIMARY KEY);""")
        if "cls" not in [r[1] for r in c.execute("PRAGMA table_info(papers)")]:
            c.execute("ALTER TABLE papers ADD COLUMN cls INT DEFAULT 10")
        for year, url, items in starter.rows():
            pid = f"sample-{year}"
            if c.execute("SELECT 1 FROM papers WHERE id=?", (pid,)).fetchone():
                continue
            c.execute("INSERT INTO papers(id,title,year,kind,url,starter) VALUES(?,?,?,?,?,1)",
                      (pid, BY_ID[pid]["title"], year, "sample", url))
            c.executemany("INSERT INTO questions(paper,setname,qno,text,marks,type,topic,conf) VALUES(?,'',?,?,?,?,?,1)",
                          [(pid, q, label, m, "source" if "(source)" in label else
                            "map" if t.startswith("map-") else paper_parser.qtype("", m), t) for q, t, m, label in items])


setup()
app = FastAPI(title="Class 10 Social Science priority questions")


@app.middleware("http")
async def local_only(request, call_next):
    # Stops other websites open in the browser from calling this app.
    from fastapi.responses import JSONResponse
    host = request.headers.get("host", "").split(":")[0]
    origin = request.headers.get("origin")
    if host not in ("127.0.0.1", "localhost") or (origin and urlparse(origin).hostname not in ("127.0.0.1", "localhost")):
        return JSONResponse({"detail": "This app only answers on this computer."}, 403)
    return await call_next(request)


_cache = {}

def ranked_topics(c, cls):
    """The order only changes when papers or topics change, so keep it between clicks."""
    stamp = tuple(c.execute("SELECT COUNT(*), SUM(id), SUM(excluded), SUM(checked) FROM questions").fetchone())
    if _cache.get(cls, (None,))[0] != stamp:
        _cache[cls] = (stamp, ranker.rank(records(c, cls), EXAM_YEAR, cls))
    return [dict(t) for t in _cache[cls][1]]


def records(c, cls=10):
    return [dict(r) for r in c.execute("""SELECT q.topic, q.marks, q.type, q.qno, p.id || q.setname AS "set", p.year, p.kind FROM questions q
        JOIN papers p ON p.id=q.paper WHERE q.topic IS NOT NULL AND q.excluded=0 AND q.conf>0.2 AND p.cls=?""", (cls,))]


# ---------- reading what the person typed ----------
FILLER = set("""important questions question from of the for in on about give me show list chapter chapters please all
and a an to class 10 10th tenth social science sst cbse exam board upcoming most top with marks mark marker asked
years year previous last which is are what will come i want need only any some type wise priority order""".split())
SUBJECT_WORDS = {"history": "History", "geography": "Geography", "geo": "Geography", "civics": "Political Science",
                 "political science": "Political Science", "polity": "Political Science", "pol science": "Political Science",
                 "economics": "Economics", "eco": "Economics"}


def understand(text, cls=10):
    t = " " + re.sub(r"[^a-z0-9\- ]+", " ", text.lower().replace("&", "and")) + " "
    t = re.sub(r"\s+", " ", t)
    out = dict(chapters=[], subject=None, marks=None, type=None, limit=None, words=[])
    if m := re.search(r"\b([1-5])\s*-?\s*(?:marks?|markers?)\b", t):
        out["marks"] = int(m.group(1)); t = t.replace(m.group(0), " ")
    if m := re.search(r"\b(?:top|first|best)\s+(\d{1,3})\b", t):
        out["limit"] = max(1, int(m.group(1))); t = t.replace(m.group(0), " ")
    elif m := re.search(r"\b(\d{1,3})\s+(?:important\s+|top\s+|most\s+)*questions?\b", t):
        out["limit"] = max(1, int(m.group(1))); t = t.replace(m.group(0), " ")
    for rx, ty in ((r"\b(mcqs?|multiple choice|objective|assertion)\b", "mcq"),
                   (r"\b(source|case)( based| study)?\b", "source"), (r"\bmaps?( work| based| pointing)?\b", "map"),
                   (r"\blong( answers?)?\b", "long"), (r"\bvery short( answers?)?\b", "very short"),
                   (r"\bshort( answers?)?\b", "short")):
        if re.search(rx, t):
            out["type"] = ty; t = re.sub(rx, " ", t); break
    # longest chapter name first, so "nationalism in india" is not read as "india"
    names = sorted(((n, c) for c, ch in CHAPTERS.items() if ch["cls"] == cls for n in {ch["name"].lower(), *ch["names"]}),
                   key=lambda x: -len(x[0]))
    subj_first = None
    for w, s in SUBJECT_WORDS.items():
        if f" {w} " in t:
            subj_first = s; t = t.replace(f" {w} ", " ")
    for n, code in names:
        if len(n) > 3 and f" {n} " in t and code not in out["chapters"]:
            out["chapters"].append(code); t = t.replace(f" {n} ", " ")
    if not out["chapters"]:
        out["subject"] = subj_first
    out["words"] = [w for w in t.split() if w not in FILLER and len(w) > 2]
    return out


def topic_matches(words, q_texts, t):
    blob = " ".join([t["name"], t["chapter_name"], t["practice"] or "", " ".join(TOPICS[t["topic"]]["keywords"])] + q_texts).lower()
    hits = sum(bool(re.search(r"\b" + re.escape(w.rstrip("s")), blob)) for w in words)
    return hits >= max(1, (len(words) + 1) // 2)


def fits(q, marks, type_):
    return (not marks or q["marks"] == marks) and (not type_ or q["type"] == type_)


@app.get("/api/questions")
def questions(q: str = "", subject: str = "", chapter: str = "", marks: int = 0, type: str = "", cls: int = 10, part: int = 0):
    u = understand(q, cls)
    chapters = [chapter] if chapter else u["chapters"]
    subject = subject or ("" if chapters else u["subject"] or "")
    marks, type = marks or u["marks"], type or u["type"]
    with db() as c:
        ranked = ranked_topics(c, cls)
        done = {r[0] for r in c.execute("SELECT topic FROM done")}
        by_topic = {}
        for r in c.execute("""SELECT q.*, p.year, p.kind, p.title, p.url, p.starter, p.school FROM questions q
                JOIN papers p ON p.id=q.paper WHERE q.topic IS NOT NULL AND q.excluded=0 AND q.conf>0.2 AND p.cls=?
                ORDER BY p.kind='board' DESC, q.conf>=0.5 DESC, p.year DESC, q.marks DESC""", (cls,)):
            by_topic.setdefault(r["topic"], []).append(dict(r))
            if r["topic"].startswith("map-") and r["marks"] == 5:      # one question for both maps
                by_topic.setdefault("map-geo" if r["topic"] == "map-history" else "map-history", []).append(dict(r))
    out = []
    for t in ranked:
        if chapters and t["chapter"] not in chapters: continue
        if subject and t["subject"] != subject: continue
        if part and t["part"] != part and not chapters: continue
        qs = by_topic.get(t["topic"], [])
        hit = [x for x in qs if fits(x, marks, type)]
        # no past question of this kind: keep the topic if its practice question fits
        usual = TOPICS[t["topic"]]["marks"]
        kind = "map" if t["topic"].startswith("map-") else paper_parser.qtype("", usual)
        if (marks or type) and not hit and not fits(dict(marks=usual, type=kind), marks, type): continue
        if u["words"] and not topic_matches(u["words"], [x["text"] for x in qs], t): continue
        seen, real, labels = set(), [], []
        for x in hit:
            key = re.sub(r"\W+", "", x["text"].lower())[:90]
            if key in seen: continue
            seen.add(key)
            row = {k: x[k] for k in ("id", "text", "marks", "type", "year", "kind", "title", "url", "qno", "answer", "school", "checked", "conf")}
            (labels if x["starter"] else real).append(row)
        model = lessons.ANSWERS.get(t["topic"])
        if model:
            t.update(practice=model["q"], answer=model)
        t.update(questions=real, labels=labels, done=t["topic"] in done)
        out.append(t)
    note = ""
    if u["words"] and not out:
        note = "Nothing matches " + " ".join(u["words"]) + ". Try a chapter name, or pick one from the list."
    for code in chapters:
        if not CHAPTERS[code]["board"]:
            note = f"{CHAPTERS[code]['name']} is not in the 2027 board paper. Schools assess it through a project or periodic test."
    return dict(read=dict(chapters=[CHAPTERS[x]["name"] for x in chapters], subject=subject, marks=marks,
                          type=type, limit=u["limit"], words=u["words"]),
                results=out[:u["limit"]] if u["limit"] else out, note=note)


@app.get("/api/lessons")
def lesson_list(cls: int = 10):
    if cls not in (9, 10): raise HTTPException(400, "Choose Class 9 or 10.")
    with db() as c:
        order = [t["topic"] for t in ranked_topics(c, cls)]
    return lessons.build(cls, order)


@app.get("/api/overview")
def overview(cls: int = 10):
    with db() as c:
        recs = records(c, cls)
        papers = [dict(r) for r in c.execute("""SELECT p.*, COUNT(q.id) n, COUNT(DISTINCT q.setname) sets,
            SUM(q.topic IS NULL OR q.conf<=0.2) unsorted, SUM(q.excluded) hidden FROM papers p LEFT JOIN questions q ON q.paper=p.id WHERE p.cls=?
            GROUP BY p.id ORDER BY p.year DESC, p.kind""", (cls,))]
        check = c.execute("SELECT COUNT(*) FROM questions JOIN papers p ON p.id=paper WHERE p.cls=? AND checked=0 AND excluded=0 AND (topic IS NULL OR conf<=0.2)", (cls,)).fetchone()[0]
        done = [r[0] for r in c.execute("SELECT topic FROM done")]
    counts = {}
    for t in TOPICS.values():
        if t["board"]: counts[t["chapter"]] = counts.get(t["chapter"], 0) + 1
    return dict(subjects=SUBJECTS, chapters=[dict(code=c, name=v["name"], subject=v["subject"], board=v["board"],
                topics=counts.get(c, 0), part=v["part"]) for c, v in CHAPTERS.items() if v["cls"] == cls],
                topics=[dict(id=t["id"], name=t["name"], chapter=t["chapter"]) for t in TOPICS.values() if t["cls"] == cls],
                papers=papers, sources=[s for s in SOURCES if s["cls"] == cls], cls=cls, to_check=check, done=len(done), exam_year=EXAM_YEAR,
                test=backtest_once(recs) if cls == 10 else None, curriculum=CURRICULUM[cls])


def backtest_once(recs):
    if _cache.get("test", (None,))[0] != len(recs):
        _cache["test"] = (len(recs), ranker.backtest(recs))
    return _cache["test"][1]


class Done(BaseModel):
    done: bool

@app.post("/api/topics/{tid}/done")
def set_done(tid: str, body: Done):
    if tid not in TOPICS: raise HTTPException(404, "Unknown topic")
    with db() as c:
        c.execute("INSERT OR IGNORE INTO done VALUES(?)" if body.done else "DELETE FROM done WHERE topic=?", (tid,))
    return {"ok": True}


# ---------- checking topics by hand ----------
@app.get("/api/check")
def to_check(cls: int = 10):
    with db() as c:
        return [dict(r) for r in c.execute("""SELECT q.id,q.text,q.marks,q.topic,q.qno,p.title FROM questions q JOIN papers p
            ON p.id=q.paper WHERE p.cls=? AND q.checked=0 AND q.excluded=0 AND (q.topic IS NULL OR q.conf<=0.2) ORDER BY q.marks DESC, q.id LIMIT 40""", (cls,))]

class Fix(BaseModel):
    topic: str | None = None      # None hides the question

@app.post("/api/questions/{qid}")
def fix(qid: int, body: Fix):
    if body.topic is not None and body.topic not in TOPICS: raise HTTPException(400, "Unknown topic")
    with db() as c:
        if body.topic:
            c.execute("UPDATE questions SET topic=?, conf=1, checked=1, excluded=? WHERE id=?",
                      (body.topic, 0 if TOPICS[body.topic]["board"] else 1, qid))
        else:
            c.execute("UPDATE questions SET excluded=1, checked=1 WHERE id=?", (qid,))
    return {"ok": True}


# ---------- importing ----------
def pdfs_from(data, name):
    """Yields (set name, pdf bytes) from a PDF or a ZIP. Nothing from the ZIP is written to disk."""
    if data[:4] == b"%PDF":
        return [(Path(name).stem, data)]
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise ValueError("The file is not a PDF or a ZIP.")
    found = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for i in z.infolist():
            if i.filename.lower().endswith(".pdf") and i.file_size <= MAX_PDF \
                    and not re.search(r"punjabi|urdu|tamil|telugu|bengali|marathi|gujarati|blind", i.filename, re.I):
                found.append(i)
        # one set from each series first (32/1/1, 32/2/1 ...), because sets in a series repeat questions
        def series(i):
            nums = re.findall(r"\d+", Path(i.filename).stem)
            return (int(nums[-1]) if len(nums) > 1 else 0, i.filename)
        found.sort(key=series)
        return [(Path(i.filename).stem, z.read(i)) for i in found[:SETS_PER_ZIP]]


def same(a, b):
    a, b = set(re.findall(r"[a-z]{3,}", a.lower())), set(re.findall(r"[a-z]{3,}", b.lower()))
    return len(a & b) / max(1, len(a | b)) > 0.75


def save_paper(meta, sets, answers=None):
    """Replaces the paper only after reading succeeded, so a failed import loses nothing."""
    kept, notes = [], set()
    for n, (setname, pdf) in enumerate(sets, 1):
        say(f"{meta['title']}: reading set {n} of {len(sets)}")
        try:
            qs, note = paper_parser.parse_pdf(pdf, cls=meta.get("cls", 10), chapter=meta.get("chapter"), progress=lambda i, total: say(
                f"{meta['title']}: scan, set {n} of {len(sets)}, page {i} of {total}"))
        except Exception as e:
            notes.add(str(e) if isinstance(e, ValueError) else f"{setname} could not be read"); continue
        if note: notes.add(note)
        for q in qs:
            if any(k["marks"] == q["marks"] and same(k["text"], q["text"]) for k in kept): continue
            kept.append(dict(q, setname=setname))
    if len(kept) < 5:
        if any("scan reader" in n for n in notes): raise ValueError("This paper is a scan, and the scan reader is not installed.")
        raise ValueError("Could not find numbered questions in it. Check that it is a Social Science question paper in English.")
    def answer_for(qno, num):
        if not answers: return None
        shared = answers.get(str(num))
        if qno[-1] in "AB" and shared and not answers.get(qno):
            return "Covers both options of this question.\n" + shared
        return answers.get(qno) or shared
    with lock, db() as c:
        c.execute("DELETE FROM papers WHERE id=?", (meta["id"],))
        c.execute("INSERT INTO papers(id,title,year,kind,url,starter,note,school,cls) VALUES(?,?,?,?,?,0,?,?,?)",
                  (meta["id"], meta["title"], meta["year"], meta["kind"], meta.get("url") or "", ". ".join(sorted(notes)), meta.get("school", ""), meta.get("cls", 10)))
        for q in kept:
            num = int(re.match(r"\d+", q["qno"]).group())
            c.execute("INSERT INTO questions(paper,setname,qno,text,marks,type,topic,conf,excluded,answer) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (meta["id"], q["setname"], q["qno"], q["text"], q["marks"], q["type"], q["topic"], q["conf"],
                       int(q["excluded"]), answer_for(q["qno"], num)))
    return len(kept)


def say(m): job["message"] = m

def download(url, cap):
    import httpx, ssl
    try:
        import truststore; ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except ImportError:
        ctx = True
    buf = io.BytesIO()
    for _ in range(5):
        u = urlparse(url)
        if u.scheme != "https" or u.hostname not in ALLOWED_HOSTS:
            raise ValueError("The link left the CBSE website, so the download was stopped.")
        with httpx.Client(verify=ctx, timeout=60, headers={"User-Agent": "Mozilla/5.0 (personal study app)"}) as h:
            with h.stream("GET", url) as r:
                if r.is_redirect:
                    url = str(r.url.join(r.headers["location"])); continue
                r.raise_for_status()
                for chunk in r.iter_bytes():
                    buf.write(chunk)
                    if buf.tell() > cap: raise ValueError("The file is larger than expected.")
                    if buf.tell() > 2**20: say(f"{job['title']}: {buf.tell() // 2**20} MB downloaded")
                return buf.getvalue()
    raise ValueError("Too many redirects.")


def cached(url, name, cap):
    """Keeps each download, so reading a paper again needs no internet."""
    folder = DATA / "downloads"
    folder.mkdir(exist_ok=True)
    f = folder / (name + Path(urlparse(url).path).suffix)
    if f.exists():
        return f.read_bytes()
    say(f"{job['title']}: downloading")
    data = download(url, cap)
    if data[:4] == b"%PDF" or zipfile.is_zipfile(io.BytesIO(data)):      # never keep an error page
        f.write_bytes(data)
    return data


def try_cached(url, name):
    try: return cached(url, name, MAX_PDF)
    except Exception: return None


def start(work):
    with lock:
        if job["running"]: raise HTTPException(409, "An import is already running. Wait for it to finish.")
        job.update(running=True, message="Starting", log=[], title="")
    def run():
        try: work()
        finally: job.update(running=False, message="")
    threading.Thread(target=run, daemon=True).start()


class Fetch(BaseModel):
    ids: list[str]

@app.post("/api/fetch")
def fetch(body: Fetch):
    picks = [BY_ID[i] for i in body.ids if i in BY_ID]
    if not picks: raise HTTPException(400, "Choose at least one paper.")
    def work():
        for s in picks:
            job["title"] = s["title"]
            try:
                if s.get("urls"):                    # several small PDFs: fetch them side by side
                    say(f"{s['title']}: downloading")
                    with ThreadPoolExecutor(5) as pool:
                        got = list(pool.map(lambda u: try_cached(u, Path(u).stem), s["urls"]))
                    sets = [(Path(u).stem, g) for u, g in zip(s["urls"], got) if g]
                    if not sets: raise OSError("nothing downloaded")
                    n = save_paper(s, sets)
                    missed = len(got) - len(sets)
                    job["log"].append(dict(ok=True, text=f"{s['title']}: {n} questions added" + (f", {missed} PDFs could not be downloaded" if missed else "")))
                    continue
                data = cached(s["url"], s["id"], MAX_ZIP)
                answers = None
                if s["answers"]:
                    try: answers = paper_parser.parse_answers(cached(s["answers"], s["id"] + "-answers", MAX_PDF))
                    except Exception: pass        # the questions still work without answers
                n = save_paper(s, pdfs_from(data, s["id"] + ".pdf"), answers)
                job["log"].append(dict(ok=True, text=f"{s['title']}: {n} questions added"))
            except Exception as e:
                traceback.print_exc()
                why = str(e) if isinstance(e, ValueError) else "could not download. Open the link in your browser, save the file, then upload it here."
                job["log"].append(dict(ok=False, text=f"{s['title']}: {why}", url=s["url"]))
    start(work)
    return {"ok": True}


@app.post("/api/upload")
async def upload(file: UploadFile = File(...), year: int = Form(...), kind: str = Form("upload"), school: str = Form(""), cls: int = Form(10)):
    if cls not in (9, 10): raise HTTPException(400, "Choose Class 9 or 10.")
    if kind not in ranker.PAPER_WEIGHT: raise HTTPException(400, "Unknown paper type")
    if not 2015 <= year <= EXAM_YEAR: raise HTTPException(400, f"Enter a year from 2015 to {EXAM_YEAR}.")
    data = await file.read(MAX_ZIP + 1)
    if len(data) > MAX_ZIP: raise HTTPException(413, "The file is over 200 MB.")
    school = school.strip()[:80]
    official = f"{kind}-{year}"
    if cls == 10 and official in BY_ID:
        meta = dict(BY_ID[official])
    else:
        name = school or Path(file.filename or "paper").stem[:60]
        meta = dict(id="up-" + re.sub(r"\W+", "-", f"{cls}-{name}-{year}-{file.filename}".lower())[:90],
                    title=f"{name} {year}", year=year, kind=kind, school=school, url="", cls=cls)
    def work():
        job["title"] = meta["title"]
        try:
            n = save_paper(meta, pdfs_from(data, file.filename or "paper.pdf"))
            job["log"].append(dict(ok=True, text=f"{meta['title']}: {n} questions added"))
        except Exception as e:
            traceback.print_exc()
            job["log"].append(dict(ok=False, text=f"{meta['title']}: {e if isinstance(e, ValueError) else 'could not be read.'}"))
    start(work)
    return {"ok": True}


@app.delete("/api/papers/{pid}")
def remove(pid: str):
    with db() as c:
        c.execute("DELETE FROM papers WHERE id=? AND starter=0", (pid,))
    setup()                       # brings back the starter topics if a sample paper was removed
    return {"ok": True}


@app.get("/api/job")
def job_state(): return job

@app.get("/")
def home(): return FileResponse(ROOT / "static" / "index.html")

app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

if __name__ == "__main__":
    import uvicorn
    if not os.environ.get("SST_NO_BROWSER"):
        threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    print(f"\nOpen http://127.0.0.1:{PORT} in your browser. Press Ctrl+C here to stop.\n")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
