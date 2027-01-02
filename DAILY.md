# Daily

`daily.chebakov.me` supports my morning study routine. This file is the short
source of truth for the features I want on the site.

## General behaviour

- Keep the daily dashboard and its sandbox IELTS tools private behind Google
  sign-in. Allow only the configured personal Google account.
- Start the new edition at 02:00 UTC year-round, or on the first startup
  or visit after that cutoff. Keep the previous edition and bookmark until then.
- Keep persistent history across restarts and avoid previously shown items.
  "On this day" content may naturally repeat each year.
- Make every block self-contained: include the useful content directly and
  treat external links as optional references.
- Prefer a few relevant, high-quality items over long feeds.
- Use a full-screen reader on desktop and mobile. For Daily and both books,
  turn pages with edge taps, desktop side buttons or left/right arrow keys.
  Toggle the menu in the center and resume the last page
  across devices on the same day. Start a new day on the cover.
- Put the 20 maths and ML problems immediately after the cover, followed by
  progress, research and Rewind. Then show chess, cars and riddles before
  French, history, sayings and poetry. Finish with timers and sources.
- Keep Daily installable and online. Save bookmarks by paper, not position.
  Use optional interactive diagrams, plots and numerical experiments across
  research, Rewind and maths. Label illustrations separately from measurements.
  Run all interactions locally; never execute generated code.

## Book readers

Read 1984 in English (Russian support for the first six chapters) and
Chapter 1 of Harry Potter in French. Tap left/right to turn a full page.
Tap the center to show controls and small Russian glosses above the words,
without moving the text. Show each chapter heading on its first page and
mark the end on its last page. Offer full Russian sentences in the RU panel.
Keep the French literal translations, voice and speed controls, and automatic
offline preparation of the chapter and selected voice. Sync a separate,
permanent bookmark for each book across devices.

## IELTS

Keep the IELTS vocabulary, speaking, and writing tools. They are an important
part of the routine and should remain focused on practical progress. Keep
vocabulary on `daily.chebakov.me`; link speaking and writing from the dashboard
but host both tools only on `sandbox.chebakov.me`. Save every successfully
evaluated writing response, its task, timing, criterion bands, and full feedback
in durable history. End writing feedback with a band-7.5 rewrite that preserves
my ideas and structure and changes only what is needed. Keep speaking prompts
hidden as text: OpenAI should read each prompt once with a random British
voice, then microphone recording and the answer timer should start together as
soon as playback ends. In speaking feedback, show the full transcript followed
by a complete band-7.5 version that preserves my ideas and wording and makes
only the smallest necessary changes.

## Vocabulary

Keep the existing English vocabulary pools and a separate French A1 pool with
the 1,000 most basic words, Russian answer choices, a simple pronunciation hint,
and standard French browser speech. Preserve source attribution for imported
word lists.

## Daily focus timers

Keep separate 25-minute timers for reading English books and Russian books.
Once started, a timer cannot be paused or reset and must run to completion,
then play a chime. Preserve every session in durable storage so future pages
can show totals, streaks, and other statistics. Allow only one focus timer to
run at a time and only one completion per activity per day.


## Chess opening names

Sample five distinct named positions daily, each on its own page, at varied
depths (4–40 half-moves). Use the fifth page for a position beyond move 11
when available. Draw from the CC0 Lichess
`chess-openings` dataset. Show the board before the move sequence and make me
choose the opening family and variation from plausible alternatives, then mark
the answer automatically. After revealing the answer, sometimes ask me to play
any known book continuation on the movable board. Keep every opening in the
random pool after a correct answer. Keep each page's attempts and answers
for the day and retain lifetime correct/attempt statistics locally.

## Riddles

Draw three Russian and three English riddles daily from the nine-book library.
Prefer a warm-up, a wordplay or metaphor puzzle, and a reasoning challenge in
each language. Vary books, avoid recent answers and use each language's pool
before repeating. Keep the day's selection across devices. Show one riddle
per reader page, with its source and separate reveals for a hint and the
explained answer. Review the books once, not on every refresh.

## On this day

Use the current date to read both the Russian and English Wikipedia date pages,
for example:

- `https://ru.wikipedia.org/wiki/24_июля`
- `https://en.wikipedia.org/wiki/July_24`

Present a concise selection of interesting historical events, holidays, and
people born on that date. Use both languages and include enough context to be
useful without opening Wikipedia.

## Sayings and catchphrases

Show three Russian and three English sayings every day. Mix recognisable
sayings with useful traditional proverbs. At daily creation time, fetch the
full Russian and English Wikiquote proverb collections and sample three unseen
entries from each language; do not build the pool around any example book,
film, or author. Use the advanced OpenAI text model to add a translation into
the other language, a short meaning, and a careful origin or usage note.
Keep the cards understandable without opening the source links and remember
selected entries so the large pools rotate without repetition.

## ML research

Review the day's notable papers and posts from:

- `https://huggingface.co/papers/`
- `https://www.alphaxiv.org/`
- `https://huggingface.co/blog`

Use arXiv for metadata and evidence. Follow [my profile](api/research_profile.md):
0-10 worthwhile items, no padding, one page each. Keep area weights
30/20/15/10/10/5/5/5 and learn from feedback. Aim for 85% direct matches,
10% adjacent ideas and 5% surprises over time. Revisit only with new evidence.

Discover fresh papers daily. Publish completed unseen reviews, carry late
selections and reviews forward, and exclude today's Rewind. Remember rejected
versions until the paper changes. Add an editorial when ready. Sort by importance, then relevance. Give each
paper 1-3 stars and cover TL;DR, what's new, mechanism, evidence and why
I should care. Use original figures or interactive examples when clearer.
Prepare via Batch only: Terra low for selection and editorial, Astra xhigh
for reviews. Follow the regular research pages on January 2-8, 2027 (02:00 UTC rollover) with five static
[2026 Rewind](RESEARCH_REWIND_2026.md) reviews, independent of feedback.

## AI spending

Track Daily's estimated OpenAI costs by day, month, model and feature, including
Batch discounts and speech. Keep token counts, never prompts or recordings.

## Math and ML problem studio

Prepare 20 problems total per day, one per reader page, mixing
mathematical analysis, linear algebra, Leningrad mathematical circles, deep
learning foundations, statistical learning and probability, pen-and-paper ML, ML system
design, ML mathematics, and proof practice.

- Sample numbered exercises from the local catalog. Show book, page or
  section and exercise number. End with daily and overall progress bars
  and days left at 20 per day. Never invent missing exercises.
  Label ML system design companion cases as adaptations.
- Analysis sources: Зорич, "Математический анализ"
  I-II; Демидович, "Сборник задач и упражнений по математическому анализу";
  Kaczor & Nowak, "Problems in Mathematical Analysis I". Cite the actual
  edition used. Include Севастьянов, Чистяков, Зубков, "Сборник задач по
  теории вероятностей" (Наука, 1980) alongside ESL.
- Use GPT-6.1 Terra for one-time extraction and classification. Keep
  required illustrations. Draw only unfinished exercises, with varied
  subjects, levels, topics and chapters. Stop when the catalog is complete.
- Use GPT-6.3 Astra with extra-high reasoning via OpenAI Batch for hints and
  solutions to new selections only. Give a full derivation for every subpart,
  with intuition and intermediate steps where helpful. Use short, spoiler-free
  titles and topic labels. Keep optional visual explanations inside
  their hint or worked step. Preserve the statements, render math
  with KaTeX and keep the saved set available while waiting.
- Carry only unopened catalog problems forward. Opening a solution counts as completion.
  Allow skipping for 14 days or reporting broken problems to exclude them.
  Remember completed exercise IDs across restarts.

## Cars

Show no more than three sampled historical or modern car models. For each one,
include a representative image, its era, defining characteristics, and why it
matters in automotive history or the modern market. Remember previously shown
models.

## Russian poetry

Select one short Russian poem or a self-contained excerpt suitable for
memorisation. Include the Russian text, author, title, and a brief note that
helps with meaning or recall. Avoid previously selected poems.
