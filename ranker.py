"""Ranks topics by the marks each one can be expected to bring in a single question paper.

For every past set we add up the marks a topic carried. Recent years and board exams weigh more,
and a topic with little history is pulled towards the average of its chapter. On hidden board
papers this covered more marks than the first version's five fixed weights.
"""
from collections import defaultdict
from syllabus import TOPICS, CHAPTERS

PAPER_WEIGHT = {"board": 1.0, "second": 0.7, "sample": 0.6, "upload": 0.5, "practice": 0.4}
YEARLY_FADE = 0.85          # each year back counts 15% less
CHAPTER_PULL = 4            # how strongly thin evidence leans on the chapter average
HALF_SYLLABUS = {2022: 0.4}


def _usable(records):
    """Board topics only. The 5-mark map question of 2023 to 2025 holds history (2) and geography (3)."""
    out = []
    for r in records:
        if r["topic"] in TOPICS and TOPICS[r["topic"]]["board"]:
            if r["topic"].startswith("map-") and r["marks"] == 5:
                out += [dict(r, topic="map-history", marks=2, qno=""), dict(r, topic="map-geo", marks=3, qno="")]
            else:
                out.append(dict(r, qno="") if r["topic"].startswith("map-") else r)
    return out


def _rates(recs, exam_year):
    sittings = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    for r in recs:
        # only one option of an either/or question is answered, so each option counts half
        value = r["marks"] * (0.5 if str(r.get("qno", ""))[-1:] in ("A", "B") else 1)
        sittings[(r["year"], r["kind"])][r.get("set", "")][r["topic"]] += value
    num, den = defaultdict(float), 0.0
    for (year, kind), sets in sittings.items():
        w = PAPER_WEIGHT[kind] * YEARLY_FADE ** max(0, exam_year - year) * HALF_SYLLABUS.get(year, 1) * len(sets) ** 0.5
        den += w
        for topics in sets.values():
            for t, v in topics.items():
                num[t] += w * v / len(sets)
    board = [t for t in TOPICS if TOPICS[t]["board"] and TOPICS[t]["cls"] == 10]
    chapter = defaultdict(list)
    for t in board:
        chapter[TOPICS[t]["chapter"]].append(num[t] / den if den else 0)
    avg = {c: sum(v) / len(v) for c, v in chapter.items()}
    rate = {t: (num[t] + CHAPTER_PULL * avg[TOPICS[t]["chapter"]]) / (den + CHAPTER_PULL) for t in board}
    return rate, avg, sittings


def _rates9(recs):
    """Class 9 has no past board papers. CBSE's teaching hours set how much each chapter is worth out of
    75 marks; practice papers on the new book decide how those marks spread over the chapter's topics."""
    hours = {c: v["hours"] for c, v in CHAPTERS.items() if v["cls"] == 9}
    hours["9S1"] = 1             # the introduction is one broad topic that practice papers rarely ask directly
    per_hour = 75 / sum(hours.values())
    seen = defaultdict(float)
    for r in recs:
        seen[r["topic"]] += r["marks"] * (0.5 if str(r.get("qno", ""))[-1:] in ("A", "B") else 1) * (2 if r["kind"] == "upload" else 1)
    rate, avg, ids = {}, {}, defaultdict(list)
    for t, v in TOPICS.items():
        if v["cls"] == 9:
            ids[v["chapter"]].append(t)
    for c, ts in ids.items():
        total = sum(seen[t] for t in ts)
        prior = max(6.0, 0.25 * total)              # shared equally, so thin evidence cannot dominate
        worth = hours[c] * per_hour if hours[c] else {"9HM": 2, "9GM": 3}[c]
        for t in ts:
            rate[t] = worth * (seen[t] + prior / len(ts)) / (total + prior)
        avg[c] = worth / len(ts)
    sittings = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    for r in recs:
        sittings[(r["year"], r["kind"])][r.get("set", "")][r["topic"]] += r["marks"]
    return rate, avg, sittings


def rank(records, exam_year, cls=10):
    recs = [r for r in _usable(records) if TOPICS[r["topic"]]["cls"] == cls]
    rate, avg, sittings = _rates9(recs) if cls == 9 else _rates(recs, exam_year)
    asked, marks, in_sets = defaultdict(set), defaultdict(list), defaultdict(int)
    for r in recs:
        asked[r["topic"]].add((r["year"], r["kind"]))
        marks[r["topic"]].append(r["marks"])
    n_sets = sum(len(s) for s in sittings.values())
    for sets in sittings.values():
        for topics in sets.values():
            for t in topics:
                in_sets[t] += 1
    top = max(rate.values(), default=0) or 1
    out = []
    for tid, value in rate.items():
        t, ch = TOPICS[tid], CHAPTERS[TOPICS[tid]["chapter"]]
        out.append(dict(topic=tid, name=t["name"], chapter=t["chapter"], chapter_name=ch["name"], subject=ch["subject"], part=ch["part"],
                        score=round(100 * value / top), raw=value, expected=round(value, 1), in_sets=in_sets[tid], sets=n_sets,
                        chapter_avg=round(avg[t["chapter"]], 1), marks_seen=sorted(set(marks.get(tid) or [t["marks"]])),
                        years=sorted({y for y, _ in asked[tid]}), practice=t["practice"],
                        asked=[dict(year=y, kind=k) for y, k in sorted(asked[tid])]))
    out.sort(key=lambda r: (-r["raw"], r["topic"]))
    for i, r in enumerate(out, 1):
        r["rank"] = i
    return out


def backtest(records, top=30):
    """Hides each recent board year, ranks from older papers only, and measures the share of each
    set's marks that the top topics would have covered. Averages over up to three years."""
    recs = [r for r in _usable(records) if TOPICS[r["topic"]]["cls"] == 10]
    results = []
    for kind in ("board", "sample"):
        for year in sorted({r["year"] for r in recs if r["kind"] == kind}, reverse=True):
            train = [r for r in recs if r["year"] < year or (kind == "board" and r["year"] == year and r["kind"] == "sample")]
            if not train or year in HALF_SYLLABUS or len({r["topic"] for r in train}) < 35:
                continue
            picks = {r["topic"] for r in rank(train, year)[:top]}
            sets = defaultdict(list)
            for r in recs:
                if r["year"] == year and r["kind"] == kind:
                    sets[r.get("set", "")].append(r)
            share = [sum(r["marks"] for r in s if r["topic"] in picks) / sum(r["marks"] for r in s) for s in sets.values()]
            results.append(dict(year=year, share=round(100 * sum(share) / len(share)), sets=len(share)))
            if len(results) == 3:
                break
        if results:
            pool = sum(t["board"] and t["cls"] == 10 for t in TOPICS.values())
            return dict(kind=kind, top=top, pool=pool, chance=round(100 * top / pool), years=results,
                        share=round(sum(r["share"] for r in results) / len(results)))
    return None
