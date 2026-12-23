# Writing Chapter Notes

One file per chapter: `backend/app/summaries/ch-<id>.md` (`ch-8.md`, `ch-e3.md`). Save the file and refresh the page: the chapter moves from "Not written yet" to its section by itself. Nothing is generated while the app runs.

## Steps for a batch

1. Extract the chapter: `.venv/bin/python scripts/rosen_text.py 8 <folder>`.
2. Read **all** of it, plus the figures and tables on the page images. Tables often lose their column order in the extracted text.
3. Write the file in the format below.
4. Compare every dose, number and unit with the book again.
5. Run `.venv/bin/python -m pytest -q tests`.
6. Look at the page on a desktop, at 375 px wide, and in dark mode.

## Content rules

- Cover every heading, patient group and treatment path in the chapter. Shorten the wording, never the content.
- Use your own words and redraw charts. Do not paste the book’s text or figures.
- Short sentences, British spelling. A table for comparisons, a chart for decisions, a list for the rest.
- **Plain text means Rosen says it.** Anything else carries a tag:
  - `[Std]` for common teaching that is not in the chapter
  - `[U: Source, year]` for a newer guideline, trial or drug label that you have opened and checked
- If the book contradicts itself or a printed dose looks wrong, say so in a `:::check` box and give the safer value with its source.
- If a newer guideline exists but cannot be read, say only that it exists.

## Header

```
---
authors: Names from the chapter
pages: 62-79
blurb: One sentence for the card.
keywords: extra words for search
---
```

## Format

| Write | For |
| --- | --- |
| `## Title {p 62-63}` | Numbered section. The page chip opens the book |
| `### Title {p 63}` | Sub-heading |
| `**bold**`, `*italic*`, `==0.1 mg/kg==` | Emphasis; the highlight is for key doses |
| `[[3]]`, `[[e3]]` | Link to another chapter |
| Markdown tables and lists | The first column becomes the row title. No `\|` inside a cell |

Blocks open with `:::name` and close with `:::`. Rows use `|` between parts.

| Block | Rows |
| --- | --- |
| `:::key` | List. Always first: the chapter in one minute |
| `:::alert Title`, `:::tip`, `:::update Title`, `:::check Title` | Any text |
| `:::mnemonic WORD \| use` | `Letter \| Title \| detail` |
| `:::timeline` | `time \| title \| what \| why` |
| `:::numbers` | `value \| label` |
| `:::proc Title \| when used` | Steps, folded until opened |
| `:::recall` | `question \| answer` |
| `:::flow Title` | A flowchart, below |

## Flowcharts

```
:::flow Severe acute pain
> Optional note under the chart
a @1,1-2 start | Severe pain | Score it
b @2,1-2 ask | Better after 15 minutes?
c @3,1 do | Repeat half the dose
d @3,2 ok | Regular doses
a -> b
b -> c : No
b -> d : Yes
c ~> b {lane=left}
:::
```

- `@row,column` places a box; `@row,first-last` makes it wider. Two or three columns read best, five is the limit.
- Kinds: `start`, `ask` (decision), `do` (action), `danger` (emergency), `ok` (end point), `note`.
- `->` is a solid arrow, `~>` a dashed one. Text after `:` is the label.
- Arrows find their own way. To choose: `{out=bottomleft in=top}` or `{lane=left}`.
- Write each chart once. On a phone the app folds the same boxes, arrows and labels into two or three columns by itself; nothing extra is written for phones. Short titles and labels fold best.
- Every box title must make sense alone. Do not call a box just "Yes".
- Tables stay tables on a phone. Up to four columns fit the screen; wider ones slide sideways under a fixed first column.
- If an arrow cannot avoid a box, the browser console names it.
