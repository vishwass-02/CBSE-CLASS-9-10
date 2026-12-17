# Social Science priority questions: Class 9 and Class 10

Ranks Social Science questions by the marks each topic is likely to carry, using past papers for Class 10
and practice papers for Class 9.

The papers themselves are not in this repository. They belong to CBSE and the sites that publish them, and the
app downloads them to your computer when you ask. Until then it shows practice questions.

Runs only on your computer. Needs Python 3.10 or newer.

## Start

- **Windows:** double-click `start.bat`
- **Mac or Linux:** run `sh start.sh`

The first start installs what it needs. Then the site opens at http://127.0.0.1:8010.

## Add the real papers

1. Click **Papers and import**.
2. Leave the ticked papers as they are and click **Fetch selected papers**.
3. If a download fails, open its link in your browser, save the file, and upload it on the same page.

Scanned papers are slow to read, about 10 minutes for each year. You can keep using the site meanwhile.

## How the order is worked out

Each topic gets the marks you can expect from it in one question paper:

- Marks it carried in every past set, averaged. Either/or options count half each.
- Recent years count more. Board exams count more than sample and school papers.
- A topic with little history is pulled towards the average of its chapter.

The top topic scores 100 and the rest are measured against it. The formula is in `ranker.py`.
Chapters, topics and keywords are in `syllabus.py`. Downloads and scan results are kept in `data`,
so fetching a paper again only re-reads it.

### Class 9

There is no board exam and no past paper for the new book, so the order works differently. CBSE's teaching
hours decide how many marks each chapter is worth. Practice papers decide how those marks spread over its
topics. Papers you upload from your own school count double. Topics are in `syllabus9.py`.

## Lesson questions and answers

Every lesson has 1, 3 and 5 mark questions and two 4-mark case-based questions with model answers, and numbered maps where the lesson has map work.
They were written for this app and are in `lessons10.py`, `lessons9.py`, `cases.py` and `maps.py`. An answer has one point per
mark. The India outline is from Natural Earth (public domain).

## The web copy

`public/` is a read-only copy for Vercel with no server behind it. It shows the order, where each topic was asked
and practice questions, with links to the original papers instead of their text. To refresh it after importing
papers, run `python export.py` and push the change.

## Tests

`pip install pytest reportlab pillow httpx` then `python -m pytest tests`
