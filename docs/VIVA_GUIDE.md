# Writing Viva topics

One file per question sheet: `backend/app/viva/<topic>.md`. Save it and refresh the page. Nothing is generated while the app runs.

## Steps

1. Read every line of the sheet. Each line is a separate question; the wording is often only a topic name.
2. Read the Rosen chapters named in the header, with their figures and tables. Then Tintinalli for what Rosen leaves out.
3. Write the ED algorithm first, then the answers.
4. Check every number and dose against the cited page.
5. Run `.venv/bin/python -m pytest -q tests/test_viva.py`. If you add a sheet, add its line count to `SHEET_LINES` there.
6. Look at the page on a desktop, at 375 px wide, and in dark mode.

## Content rules

- Every line of the sheet gets an answer. The algorithm covers **every** patient path, including late arrival, contraindications and shock.
- Give the reason for each important step, and what each test is for.
- Short sentences, your own words, British spelling. Never paste the book’s text or figures.
- Every fact carries its source:
  - `{R 886}` Rosen, `{T 344}` Tintinalli. Also `{R 1036, 1037}`, `{R 855-867}`, `{R 330; T 344}`. These are printed page numbers.
  - `[U: Source, year]` a newer guideline or trial that you opened and checked
  - `[Std]` common teaching that is in neither book
- Where the books disagree or misprint, say so in a `:::check` box and give the answer to use.

## Format

```
---
title: COPD
icon: wind
order: 4
sheet: COPD
chapters: 60, 2, 10
blurb: One sentence for the card.
keywords: extra words for search
---
## Algorithm: acute exacerbation

# Group heading
## Q: A clear question
sheet: the sheet’s own wording || a second line answered here
star: 1
say: What to say first, in two or three sentences.

The full answer.
```

`star` is 1 for “imp” and 2 for “very imp” on the sheet; leave it out otherwise. Tables, boxes and flowcharts are the same as in `SUMMARY_GUIDE.md`. In a flowchart, route options go before the label: `a -> b {lane=left} : No`.

## Opening the book from a citation

This is switched off. To turn it on, set `VV_OPEN_PAGES = true` in `frontend/viva.js` and raise the `?v=` number in `frontend/index.html`.
