"""Puts the lesson-wise questions, answers and maps together for both classes."""
import cases, lessons9, lessons10, maps
from syllabus import CHAPTERS, TOPICS


def _answers(mod):
    out, question = {}, None
    for line in mod.ANSWERS.strip().splitlines():
        if line.startswith("Q:"):
            question = line[2:].strip(); continue
        tid, marks, points = [p.strip() for p in line.split("|")]
        out[tid] = dict(q=question or TOPICS[tid]["practice"], marks=int(marks), points=[p.strip() for p in points.split(" ; ")], topic=tid)
        question = None
    return out


ANSWERS = {**_answers(lessons10), **_answers(lessons9)}


def build(cls, order=()):
    """order: topic ids from most to least important, used to sort each lesson's questions."""
    mod, place = (lessons9 if cls == 9 else lessons10), {t: i for i, t in enumerate(order)}
    groups = maps.groups(cls)
    out, case = {}, cases.cases()
    for code, ch in CHAPTERS.items():
        if ch["cls"] != cls:
            continue
        qs = sorted((a for t, a in ANSWERS.items() if TOPICS[t]["chapter"] == code), key=lambda a: place.get(a["topic"], 999))
        one = [dict(q=q.strip(), a=a.strip()) for q, a in (l.split(" = ", 1) for l in mod.ONE.get(code, "").strip().splitlines())]
        extra = []
        for line in mod.EXTRA.strip().splitlines():
            c, marks, q, points = [p.strip() for p in line.split("|")]
            if c == code:
                extra.append(dict(q=q, marks=int(marks), points=[p.strip() for p in points.split(" ; ")], topic=None))
        qs += extra
        out[code] = dict(one=one, three=[q for q in qs if q["marks"] == 3], five=[q for q in qs if q["marks"] == 5], case=case.get(code, []),
                         maps=[i for i, g in enumerate(groups) if code in g["chapters"]])
    return dict(lessons=out, maps=groups, outline=maps.outline(), size=[maps.W, maps.H], map_note=maps.NOTE[cls])
