"""Turns a question paper PDF into a list of questions with marks and topics."""
import hashlib
import json
import os
import re
import sys
import pymupdf
from syllabus import CHAPTERS, TOPICS, EXCLUDED_PHRASES

STOP = set("""a an the of in on at to for from by with and or is are was were be been it its this that these those
which what who why how when where as into than then not no any all both only one two three four five about their
his her he she they them we you your can could may would should will has have had do does did explain describe
state mention give name write read following given option options choose correct statement statements question
answer answers between during after before under over each other most more some such so if but also india""".split())
CAPS = {"GDP", "MNC", "SHG", "NCF", "BJP", "TV", "BMI", "HDR", "NTPC", "II", "III", "IV", "VI", "B", "C", "D", "R", "P", "X", "Y", "Z", "SBQ", "VSA"}
_WORD = re.compile(r"^[(\[\"'“‘]*([A-Za-z][A-Za-z'’\-]*)[)\]\"'”’.,;:?!]*$")
SETS_SUBJECT = ["History", "Geography", "Political Science", "Economics"]


def english_line(text):
    """False for Hindi lines, including Hindi typed in old fonts that look like random letters."""
    if re.search(r"[ऀ-ॿ]", text):
        latin = len(re.findall(r"[A-Za-z]", text))
        return latin > 3 * len(re.findall(r"[ऀ-ॿ]", text))
    if re.search(r"[\u3400-\u9fff\uac00-\ud7af]", text):
        return False                             # scan reader guessing at Hindi letters
    if re.search(r"\([A-D]\)", text) and not re.search(r"[A-Za-z0-9]", re.sub(r"\([A-Da-d]\)", "", text)):
        return False                             # option letters whose Hindi text was lost
    toks = text.split()
    words = [t for t in toks if re.search(r"[A-Za-z\u0080-￿]", t)]
    if not words:
        return True                              # only numbers: keep, could be a question number
    good = 0
    for t in words:
        if re.match(r"^[(\[]?([A-Da-d]|[ivxIVX]{1,4})[).\]]+$", t):
            good += 1; continue
        m = _WORD.match(t)
        if not m:
            good += bool(re.match(r"^[(\[]?([A-Da-d]|[ivxIVX]{1,4})[).\]]*$", t))
            continue
        w = m.group(1)
        if w.lower() in STOP or (w.isupper() and (re.search(r"[AEIOUY]", w) or w in CAPS)):
            good += 1
        elif re.search(r"[aeiouyAEIOUY]", w) and not re.search(r"[a-z][A-Z]", w):
            good += 1
    return good / len(words) >= 0.6


def _cluster(words, height, width):
    """words: (x0, y0, x1, y1, text). Returns visual lines as dicts."""
    words = [w for w in words if w[4].strip()]
    words.sort(key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    rows = []
    for w in words:
        mid, h = (w[1] + w[3]) / 2, w[3] - w[1]
        if rows and abs(mid - rows[-1]["mid"]) < max(3, 0.45 * h):
            rows[-1]["w"].append(w)
        else:
            rows.append({"mid": mid, "w": [w]})
    out = []
    for r in rows:
        ws = sorted(r["w"], key=lambda w: w[0])
        text = " ".join(w[4] for w in ws).strip()
        text = re.sub(r"~?\s*\b32/\d/\d\s*~?|~+|_{6,}|\(\s*\)|\[\s*\]|[\uf000-\uf0ff]", " ", text)
        text = re.sub(r"^[\s,.()\[\]|]+(?=\d{1,2}\s*\.)", "", re.sub(r"\s+", " ", text)).strip()
        if not text or re.fullmatch(r"\d{4}-\d( Page.*)?", text):
            continue
        y = r["mid"] / height
        # page numbers and running footers
        if (y < 0.07 or y > 0.92) and (re.fullmatch(r"[\W\d]*(page)?[\W\d]*(of)?[\W\d]*", text, re.I)
                                       or re.search(r"P\.?T\.?O|^\W*32/\d", text)):
            continue
        marks = None
        last = ws[-1]
        if last[0] / width > 0.80 and len(ws) > 1:
            m = re.fullmatch(r"[\[(]?(\d(?:\s*[+×xX*]\s*\d)*)(?:\s*=\s*(\d))?[\])]?", last[4].strip())
            if m:
                marks = _marks(last[4])
                text = " ".join(w[4] for w in ws[:-1]).strip()
        # position of the first real word, ignoring stray marks the scan reader saw before it
        first = next((w for w in ws if re.search(r"[A-Za-z0-9]", w[4]) and not re.fullmatch(r"\W*[A-D]?\W*", w[4])), ws[0])
        out.append({"text": text, "marks": marks, "x": float(first[0] / width)})
    return out


def _marks(s):
    s = s.strip("[]() ").replace("×", "x").replace("X", "x").replace("*", "x").replace(" ", "")
    if "=" in s:
        s = s.split("=")[-1]
    try:
        total = 0
        for part in s.split("+"):
            p = 1
            for f in part.split("x"):
                p *= int(f)
            total += p
        return total if 1 <= total <= 6 else None
    except ValueError:
        return None


CACHE = None      # folder for what the scan reader saw; the app sets it
_ocr = None
def _ocr_words(page):
    global _ocr
    if _ocr is None:
        try:
            from importlib.util import find_spec
            if not find_spec("pyclipper"):
                sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "compat"))
            from rapidocr import RapidOCR, EngineType
        except ImportError:
            raise ValueError("This paper is a scan, and the scan reader is not installed.")
        # onnxruntime is not available for every Python version; OpenVINO reads the same models
        if find_spec("onnxruntime") and not os.environ.get("SST_OPENVINO"):
            engine = EngineType.ONNXRUNTIME
        elif find_spec("openvino"):
            engine = EngineType.OPENVINO
        else:
            raise ValueError("This paper is a scan, and the scan reader is not installed.")
        _ocr = RapidOCR(params={f"{part}.engine_type": engine for part in ("Det", "Cls", "Rec")})
    import numpy as np
    pix = page.get_pixmap(dpi=150, colorspace=pymupdf.csRGB, alpha=False)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, 3)
    res = _ocr(img[:, :, ::-1])
    k, words = 72 / 150, []
    if res is None or res.boxes is None:
        return words
    for box, text, score in zip(res.boxes, res.txts, res.scores):
        if score < 0.6:
            continue
        xs, ys = [p[0] * k for p in box], [p[1] * k for p in box]
        words.append((min(xs), min(ys), max(xs), max(ys), text))
    return words


def read_lines(pdf_bytes, ocr=False, progress=None):
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    lines, scanned = [], 0
    saved, store = {}, None
    if ocr and CACHE:
        store = os.path.join(CACHE, hashlib.sha1(pdf_bytes).hexdigest() + ".json")
        if os.path.exists(store):
            with open(store, encoding="utf-8") as f:
                saved = json.load(f)
    for i, page in enumerate(doc):
        words = [w[:5] for w in page.get_text("words")]
        if len(words) < 25 and page.get_images():
            scanned += 1
        if ocr:
            if progress:
                progress(i + 1, len(doc))
            words = saved[str(i)] if str(i) in saved else _ocr_words(page)
            saved[str(i)] = [[round(float(v), 1) for v in w[:4]] + [w[4]] for w in words]
        r = page.rect
        lines += [l for l in _cluster(words, r.height, r.width) if english_line(l["text"])]
    if store:
        os.makedirs(CACHE, exist_ok=True)
        with open(store, "w", encoding="utf-8") as f:
            json.dump(saved, f, ensure_ascii=False)
    return lines, scanned, len(doc)


_NUM = re.compile(r"^(?:Q\.?\s*(?:No\.?)?\s*)?(\d{1,2})([AB](?=\s|\.|\)|$))?"
                  r"\s*(?:[.):]+\s*(?=\D|$)|\.1(?=\s)|\s+|$)(.*)$")
_NOISE = re.compile(r"assessment scheme of the academic|session i\.?e\.? 20\d\d|^Page \d+ of \d+|^\W*\d*\s*Social Science\W*X\b|^Sample Question Paper\b.*20\d\d|no change in the question paper design|^SECTION\b|^SUBJECTIVE|^Q\.?\s*No|^\(?\s*(HISTORY|GEOGRAPHY|"
                    r"POLITICAL SCIENCE|ECONOMICS)\b[^a-z]*$|^MM$|^\(\d+ marks\)$|^Options?\s*:?$|P\.T\.O|^\(?\d+\s*[x×]\s*\d+\s*=\s*\d+\)?$|"
                    r"^\(?(Multiple Choice|Very Short Answer|Short Answer|Long Answer|Case.?Based|Map.?(Skill )?Based)", re.I)
_VI = re.compile(r"visually impaired|visual impairment|in lieu of q", re.I)
_OR = re.compile(r"^\W*OR\W*$")


_INSTR = re.compile(r"questions are compulsory|question paper (is|has|contains|comprises)|no overall choice|not exceed|"
                    r"Instructions are given|separate question has been provided|as per the weightage|carry \d marks? each|"
                    r"Map Based question divided|three sub-?\s?questions", re.I)
_SUBJ = re.compile(r"^\W*(?:(?:SECTION|PART)\W*[A-D]\b\W*)?(HISTORY|GEOGRAPHY|POLITICAL SCIENCE|ECONOMICS)\b", re.I)
_END = re.compile(r"^\W*(Map )?for questions? (no|number)|POLITICAL OUTLINE MAP OF INDIA", re.I)


def _chain(lines, start):
    """Follow question numbers 1, 2, 3... from a starting line. Allows up to three missed numbers."""
    hits, want = [], int(_NUM.match(lines[start]["text"]).group(1))
    for i in range(start, len(lines)):
        m = _NUM.match(lines[i]["text"])
        if not m:
            continue
        n, rest = int(m.group(1)), m.group(3)
        if n == want or (want < n <= want + 3 and want > 1 and len(rest.split()) >= 5 and not _INSTR.search(rest)):
            hits.append((i, n))
            want = n + 1
    return hits


def _column(lines, floor=0):
    """Question numbers share one left-hand column; numbered points inside answers are indented.
    Finds the column holding the longest run of rising numbers."""
    cands = [(i, int(m.group(1)), l["x"]) for i, l in enumerate(lines)
             if i >= floor and (m := _NUM.match(l["text"])) and 1 <= int(m.group(1)) <= 40 and not _INSTR.search(l["text"])]
    best = []
    for x0 in sorted({round(c[2], 2) for c in cands}):
        col = [c for c in cands if abs(c[2] - x0) <= 0.025]
        run = []                                  # run[k] = (numbers covered, gaps, previous index)
        for k, (i, n, _) in enumerate(col):
            b = (1, -(n - 1), -1)
            for j in range(k):
                if 0 < n - col[j][1] <= 6:
                    s = (run[j][0] + 1, run[j][1] - (n - col[j][1] - 1), j)
                    if s[:2] > b[:2]:          # on a tie keep the earlier line, so "6A" wins over "6B"
                        b = s
            run.append(b)
        if not run:
            continue
        k = max(range(len(run)), key=lambda k: (run[k][:2], -k))
        chain, key = [], run[k][:2]
        while k >= 0:
            chain.append((col[k][0], col[k][1])); k = run[k][2]
        if not best or key > best[0]:
            best = (key, chain[::-1])
    return best[1] if best else []


def split_questions(lines, cls=10):
    floor = 0
    for i, l in enumerate(lines[:max(80, len(lines) // 3)]):
        if _INSTR.search(l["text"]) and (not floor or i - floor < 15):
            floor = i + 1
    best = _column(lines, floor)
    for s in [i for i, l in enumerate(lines) if i >= floor and (m := _NUM.match(l["text"])) and int(m.group(1)) in (1, 2)]:
        c = _chain(lines, s)
        if len(c) > len(best) + 2:                # only when the page has no clear number column
            best = c
    out = []
    top = best[-1][1] if best else 0
    # The fixed CBSE pattern only applies if the map questions are where the pattern puts them.
    def body(k):
        a, b = best[k][0], best[k + 1][0] if k + 1 < len(best) else len(lines)
        return " ".join(l["text"] for l in lines[a:b])
    map_at = {n for k, (_, n) in enumerate(best) if re.search(r"outline (political )?map of India|locate and label|marked on the (same|given)", body(k), re.I)}
    subject_at, cur_subject = [], None
    for l in lines:
        if len(l["text"].split()) <= 8 and (m := _SUBJ.match(l["text"])):
            cur_subject = m.group(1).title()
        subject_at.append(cur_subject)
    fixed = 0 if cls == 9 else top if (top == 38 and map_at & {9, 19}) or (top == 37 and 37 in map_at) else 0
    for k, (i, n) in enumerate(best):
        end = best[k + 1][0] if k + 1 < len(best) else len(lines)
        m = _NUM.match(lines[i]["text"])
        block = [dict(lines[i], text=m.group(3))] + lines[i + 1:end]
        clean = []
        for l in block:
            if _VI.search(l["text"]) or (_END.search(l["text"]) and k > 25):
                break
            if _NOISE.search(l["text"]):
                continue
            clean.append(l)
        is_case = any(re.match(r"^Read the (given )?(source|text|passage|extract)", l["text"], re.I) for l in clean[:2]) or any(re.match(rf"^\(?{n}\s*\.\s*[1-4]\b", l["text"]) for l in clean)
        is_map = any(re.search(r"outline (political )?map|locate and label", l["text"], re.I) for l in clean)
        parts, cur = [], []
        for l in clean:
            if _OR.match(l["text"]) and not is_case and not is_map:
                parts.append(cur); cur = []
            else:
                cur.append(l)
        parts.append(cur)
        parts = [p for p in parts if len(" ".join(l["text"] for l in p).split()) >= 3]
        for j, p in enumerate(parts[:2]):
            given = [l["marks"] for l in p if l["marks"]]
            got = given[-1] if given and not is_case else None
            # a bare number on its own line right after the text is the marks column
            kept = []
            for l in p:
                if re.fullmatch(r"\W*\d{1,2}\W*", l["text"]):
                    v = int(re.sub(r"\D", "", l["text"]))
                    if 1 <= v <= 5 and got is None and not is_case:
                        got = v
                    continue
                kept.append(l)
            text = re.sub(rf"^{n}\s*[AB]\b[.):]?\s*", "", tidy(kept))
            text = _unjunk(text)
            if cls == 9:
                text = re.sub(r"\s*Class 9 Social Science\s*\|.*?(Test \d|Paper \d+|$)|\s*\(\d+ questions? ×.*?\)|\s*\(Application Based.*?\)", "", text)
                text = re.sub(r"^Answer either \(A\) or \(B\)\s*:?\s*(\(A\)\s*)?", "", text).strip()
            text = re.sub(r"^\(?[ABab]\)\s*:?\s*", "", text)
            if len(parts) > 1:
                text = re.sub(r"^[AB]\s+(?=[\"'‘“]|[A-Z])", "", text)
            text = re.sub(r"\s*\(?\b\d\s*(?:[+xX×]\s*\d\s*)+[+=]?\s*(?:=\s*\d)?\)?(?=\s|$)", "", text)
            if len(re.findall(r"\b[A-Za-z]?[a-z]{2,}\b", text)) < 5:
                continue
            options = len(re.findall(r"\([A-Da-d]\)|^[A-Da-d]\.", text, re.M)) >= 3
            marks = (pattern_marks(n, fixed) or (4 if is_case else None) or (1 if options else None) or got
                     or (5 if len(parts) > 1 else 3 if n > 20 else 2))
            if cls == 9:
                marks = got or marks9(text, options, len(parts) > 1, n, top)
            out.append(dict(qno=f"{n}{'AB'[j] if len(parts) > 1 else ''}", text=text, marks=marks,
                            type=qtype(text, marks, is_case), hint=(subject_at[i] or (hint9(n) if top == 38 else None)) if cls == 9 else section_hint(n, fixed)))
    for a, b in zip(out, out[1:]):                # both options of an either/or question carry the same marks
        if a["qno"][-1] == "A" and b["qno"] == a["qno"][:-1] + "B":
            a["marks"] = b["marks"] = max(a["marks"], b["marks"])
            for q in (a, b):
                q["type"] = qtype(q["text"], q["marks"])
    return out


def _unjunk(text):
    """Removes leftovers of Hindi text that the scan reader turned into stray letters."""
    m = re.match(r"^(.{0,70}?)\b\d{1,2}\s*\.\s*(?=[\"'“‘]?[A-Z])", text, re.S)
    if m and not re.search(r"[a-z]{4,}", m.group(1)):
        text = text[m.end():]
    keep = [l for l in text.split("\n") if not re.fullmatch(r"[\W\dIV]*", l)]
    return re.sub(r"(\s*\(\s*\)|\s*[{}]+|\s+\d{4}-\d(\s\d\d)?$)", "", "\n".join(keep)).strip()


def tidy(lines):
    out = []
    for l in lines:
        t = re.sub(r"\s+", " ", l["text"]).strip()
        t = re.sub(r"^(?:\(?[AB]\)|[AB]\.)\s+(?=[A-Z].{25})", "", t) if not out else t
        if not t:
            continue
        new = re.match(r"^(\(?[A-Da-d][).]|\(?[ivxIVX]{1,4}[).]|\d{1,2}\.\d|Assertion|Reason|Source|Note)", t)
        if out and not new:
            out[-1] += " " + t
        else:
            out.append(t)
    return "\n".join(out)


def pattern_marks(n, top):
    """CBSE's fixed paper patterns: 38 questions (2026 on) and 37 questions (2023 to 2025)."""
    if top == 38:
        if n in (5, 9, 16, 24, 25): return 2
        if n in (6, 19, 26, 35, 36, 37): return 3
        if n in (8, 18, 28): return 4
        if n in (7, 17, 27, 38): return 5
        return 1
    if top == 37:
        return 1 if n <= 20 else 2 if n <= 24 else 3 if n <= 29 else 5 if n <= 33 else 4 if n <= 36 else 5
    return None


def hint9(n):
    return "History" if n <= 9 else "Geography" if n <= 18 else "Political Science" if 20 <= n <= 28 else "Economics" if n >= 30 else None


def marks9(text, options, either_or, n, top):
    """Practice papers often leave the marks column out, so read them from the wording."""
    if top == 13:                                  # chapter tests: 5 x 1, 4 x 2, 4 x 3
        return 1 if n <= 5 else 2 if n <= 9 else 3
    t = text.lower()
    if re.search(r"read the (following|given) (source|case|passage|text|extract)|read the following and", t):
        return 4
    if options:
        return 1
    if re.search(r"\b(any )?two\b|40.{0,3}50 words", t):
        return 2
    if re.search(r"\b(any )?three\b|50.{0,3}60 words", t):
        return 3
    return 5 if either_or else 3


def section_hint(n, top):
    if top == 38:
        return SETS_SUBJECT[0 if n <= 9 else 1 if n <= 19 else 2 if n <= 28 else 3]
    return None


def qtype(text, marks, is_case=False):
    if re.search(r"outline (political )?map|locate and label|map of india", text, re.I):
        return "map"
    if is_case or marks == 4:
        return "source"
    return {1: "mcq", 2: "very short", 3: "short"}.get(marks, "long")


def _norm(t):
    t = t.lower().replace("’", "'").replace("‘", "'")
    return " " + re.sub(r"[^a-z0-9'%\-.]+", " ", t).replace(". ", " ") + " "


_KW = []
for _t in TOPICS.values():
    for _k in _t["keywords"]:
        _KW.append((_t["id"], re.compile(r"(?<![a-z])" + re.escape(_norm(_k).strip()) + r"(?![a-z])"),
                    1.0 + 1.1 * (len(_k.split()) - 1) + (0.5 if len(_k) > 8 else 0)))


def tag(text, hint=None, cls=10, chapter=None):
    """Returns (topic id or None, confidence 0..1, excluded?)."""
    norm = _norm(text)
    stem = _norm(re.split(r"\n\(?[Aa][).]", text)[0])
    if re.search(r"outline (political )?map|locate and label", norm):
        if cls == 9:
            old = re.search(r"pataliputra|trade route|harappa|capital|ancient|port|empire|mahajanapada|site", norm)
            return ("n-map-hist" if hint == "History" or (old and hint != "Geography") else "n-map-geo"), .9, False
        hist = len(re.findall(r"congress|satyagraha|movement|session|indigo|jallianwala", norm))
        geo = len(re.findall(r"dam|port|plant|coal|iron|airport|software|oil|soil|producing", norm))
        if hint == "History" or (hist > geo and hint != "Geography"):
            return "map-history", .9, False
        return "map-geo", .9, False
    score = {}
    for tid, rx, w in _KW:
        if TOPICS[tid]["cls"] != cls or (chapter and TOPICS[tid]["chapter"] != chapter):
            continue
        in_stem, total = len(rx.findall(stem)), len(rx.findall(norm))
        if total:
            s = w * (min(in_stem, 2) * 1.5 + min(total - in_stem, 2) * 0.5)
            if hint and CHAPTERS[TOPICS[tid]["chapter"]]["subject"] != hint:
                s *= 0.25
            score[tid] = score.get(tid, 0) + s
    excluded = sum(p in norm for p in EXCLUDED_PHRASES) if cls == 10 else 0
    if not score or max(score.values()) < 1:
        return (nearest(norm if cls == 9 else stem, hint, cls, chapter), 0.35 if chapter else 0.2, bool(excluded))
    ranked = sorted(score.items(), key=lambda kv: -kv[1])
    best, s1 = ranked[0]
    s2 = ranked[1][1] if len(ranked) > 1 else 0
    conf = min(1, s1 / 4) * (0.5 + 0.5 * (s1 - s2) / s1)
    if s1 < 1:
        return None, conf, bool(excluded)
    return best, round(conf, 2), bool(excluded and s1 < 4) or not TOPICS[best]["board"]


def _stems(text):
    out = set()
    for w in re.findall(r"[a-z]{4,}", text.lower()):
        if w in STOP or w in _COMMON:
            continue
        out.add(re.sub(r"(isation|ization|ising|izing|ised|ized|ments?|ings?|ions?|ers?|ed|es|s|e|y|ies)$", "", w)[:9])
    return out


_COMMON = set("""statement statements explain support suitable arguments examples following correct option options choose
appropriate carefully source read answer questions follow given below assertion reason column match pairs matched blank
fill india indian describe examine analyse justify country countries people important importance different role way ways
steps government three points features main major identify picture shown""".split())
_DOCS = {t["id"]: _stems(" ".join([t["name"], t["practice"] or "", " ".join(t["keywords"])])) for t in TOPICS.values()}
_DF = {}
for _s in _DOCS.values():
    for _w in _s:
        _DF[_w] = _DF.get(_w, 0) + 1


def nearest(text, hint, cls=10, chapter=None):
    """A guess for questions with no known phrase: the topic sharing the most unusual words."""
    words, best = _stems(text), (0, None)
    for tid, doc in _DOCS.items():
        if TOPICS[tid]["cls"] != cls or (chapter and TOPICS[tid]["chapter"] != chapter):
            continue
        if not TOPICS[tid]["board"] or (hint and CHAPTERS[TOPICS[tid]["chapter"]]["subject"] != hint):
            continue
        s = sum(1 / _DF[w] for w in words & doc) / (1 + len(doc) / 60)
        if s > best[0]:
            best = (s, tid)
    return best[1] if best[0] >= 0.35 else None


def parse_pdf(pdf_bytes, progress=None, allow_ocr=True, cls=10, chapter=None):
    """Returns (questions, note). Uses the scan reader only when the PDF has no usable text."""
    lines, scanned, pages = read_lines(pdf_bytes)
    qs, note = split_questions(lines, cls), ""
    numbers = {int(re.match(r"\d+", q["qno"]).group()) for q in qs}
    # Some PDFs hold text that is only partly readable, so a paper with many gaps is read as a scan too.
    if allow_ocr and (len(qs) < 10 or len(numbers) < 0.8 * max(numbers)):
        ocr_lines, _, _ = read_lines(pdf_bytes, ocr=True, progress=progress)
        qs2 = split_questions(ocr_lines, cls)
        if len(qs2) > len(qs):
            qs, note = qs2, "Read from a scan"
    for q in qs:
        q["topic"], q["conf"], q["excluded"] = tag(q["text"], q.pop("hint"), cls, chapter)
    return qs, note


def parse_answers(pdf_bytes):
    """Marking scheme PDF to {question number: answer text}."""
    lines, _, _ = read_lines(pdf_bytes)
    best, out = _column(lines), {}
    if not best:
        return out
    edge = sorted(lines[i]["x"] for i, _ in best)[len(best) // 2]
    for k, (i, n) in enumerate(best):
        end = best[k + 1][0] if k + 1 < len(best) else len(lines)
        # a second line numbered n is option B of the same question
        begin = [j for j in range(best[k - 1][0] + 1 if k else 0, end) if (m := _NUM.match(lines[j]["text"]))
                 and int(m.group(1)) == n and abs(lines[j]["x"] - edge) <= 0.025]
        whole = k + 1 < len(best) and best[k + 1][1] == n + 1 or k + 1 == len(best)
        spans = [(j, (begin + [end])[b + 1]) for b, j in enumerate(begin)]
        for b, (s, e) in enumerate(spans[:2]):
            block = [dict(lines[s], text=_NUM.match(lines[s]["text"]).group(3))] + lines[s + 1:e]
            if any(_VI.search(l["text"]) for l in block):
                block = block[:next(q for q, l in enumerate(block) if _VI.search(l["text"]))]
            block = [l for l in block if not _NOISE.search(l["text"]) and not re.fullmatch(r"[\W\d]*", l["text"])]
            if not whole and b == len(spans) - 1:
                block = block[:1]                 # the next number was not found, so later lines may belong to it
            text = tidy(block)
            if text:
                out[f"{n}{'AB'[b] if len(spans) > 1 else ''}"] = text
    return out
