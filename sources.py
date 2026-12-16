"""Official CBSE papers the Fetch button downloads. Only these sites are ever contacted."""
ALLOWED_HOSTS = {"www.cbse.gov.in", "cbse.gov.in", "cbseacademic.nic.in",
                 "www.tiwariacademy.com", "tiwariacademy.com"}
Q = "https://www.cbse.gov.in/cbsenew/question-paper/"
S = "https://cbseacademic.nic.in/web_material/SQP/ClassX_%s/SocialScience-%s.pdf"
def _sample(year, folder):
    return dict(id=f"sample-{year}", title=f"Sample paper for the {year} exam", year=year, kind="sample",
                url=S % (folder, "SQP"), answers=S % (folder, "MS"), size="under 2 MB")
def _zip(id, title, year, kind, path, size):
    return dict(id=id, title=title, year=year, kind=kind, url=Q + path, answers=None, size=size)
SOURCES = [
    _sample(2027, "2026_27"), _sample(2026, "2025_26"), _sample(2025, "2024_25"), _sample(2024, "2023_24"),
    _zip("board-2026", "Board exam 2026", 2026, "board", "2026/X/Social_Science.zip", "52 MB"),
    _zip("board-2025", "Board exam 2025", 2025, "board", "2025/X/087_Social_Science.zip", "53 MB"),
    _zip("board-2024", "Board exam 2024", 2024, "board", "2024/X/SOCIAL_SCIENCE.zip", "39 MB"),
    _zip("board-2023", "Board exam 2023", 2023, "board", "2023/X/SOCIAL_SCIENCE.zip", "39 MB"),
    _zip("board-2022", "Board exam 2022 (Term 2, half the syllabus)", 2022, "board", "2022/X/SST.zip", "22 MB"),
    _zip("second-2026", "Second board exam 2026", 2026, "second", "2026-COMPTT/Second_Board_X/Social_Science.zip", "21 MB"),
    _zip("second-2025", "Compartment exam 2025", 2025, "second", "2025-COMPTT/X/Social_Science.zip", "2 MB"),
    _zip("second-2024", "Compartment exam 2024", 2024, "second", "2024-COMPTT/X/SOCIAL_SCIENCE.zip", "6 MB"),
    _zip("second-2023", "Compartment exam 2023", 2023, "second", "2023-COMPTT/X/Social_Science.zip", "14 MB"),
    _zip("second-2022", "Compartment exam 2022", 2022, "second", "2022-COMPTT/X/SOCIAL_SCIENCE.zip", "10 MB"),
]
T = "https://www.tiwariacademy.com/app/uploads/2025/02/Class-9-Social-Science-"
_P2 = {1: ("9G3", "Oceans and Life", 5), 2: ("9G4", "Life on Earth", 3), 3: ("9H3", "Resistance and Resilience", 3),
       4: ("9P3", "Governance and Public Policy", 3), 5: ("9E3", "Managing Your Personal Finances", 3), 6: ("9E4", "From Ideas to Startups", 3)}
for _s in SOURCES:
    _s["cls"] = 10
SOURCES.append(dict(id="c9-practice", cls=9, title="Ten practice papers on Part 1 (Tiwari Academy)", year=2027, kind="practice",
                    urls=[f"{T}Sample-Paper-{n}.pdf" for n in range(1, 11)], url="https://www.tiwariacademy.com/news/class-9-social-science-sample-papers/",
                    answers=None, size="10 PDFs"))
SOURCES += [dict(id=f"c9-p2-{n}", cls=9, title=f"Chapter tests: {name} (Tiwari Academy)", year=2027, kind="practice", chapter=code,
                 urls=[f"{T}Part-2-Chapter-{n}-Test-{k}.pdf" for k in range(1, count + 1)], answers=None, size=f"{count} PDFs",
                 url=f"https://www.tiwariacademy.com/ncert-solutions/class-9/social-science/part-2-chapter-{n}/")
            for n, (code, name, count) in _P2.items()]
BY_ID = {s["id"]: s for s in SOURCES}
