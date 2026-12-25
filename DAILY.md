# Daily

`daily.chebakov.me` supports my morning study routine. This file is the short
source of truth for the features I want on the site.

## General behaviour

- Keep the daily dashboard and its sandbox IELTS tools private behind Google
  sign-in. Allow only the configured personal Google account.
- Refresh daily content at 00:00 in the configured site timezone, or on the
  first startup or visit after the date changes.
- Keep persistent history across restarts and avoid previously shown items.
  "On this day" content may naturally repeat each year.
- Make every block self-contained: include the useful content directly and
  treat external links as optional references.
- Prefer a few relevant, high-quality items over long feeds.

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

## Chess drills

Keep this repertoire-recall block hidden from the daily page until I ask to
restore it. Preserve its implementation and stored progress for later work.

Pull the latest 100 standard games for `unlimited_bezdarnost` from Chess.com
and prepare ten repertoire-recall positions every day: five matched positions
from those games and five deeper positions from opening theory.

- For White, practise the Italian Game Classical Center Attack; the Knights
  Attack/Polerio line with the Be2 retreat after `...Na5`, `...c6`, and
  `...bxc6`; the French Advance with c3 and Bd3 after the
  `...Nc6`/`...Qb6` setup; the Caro-Kann Advance with immediate c4 after
  `...Bf5`, `Nf3`, `...e6`, `Be2`, `...c5`; and the g3/Bg2 fianchetto against
  the Sicilian Najdorf.
- For Black, practise the Sicilian Accelerated Dragon, including anti-Sicilian
  sidelines such as early h3, c4, c3, Bc4, and closed setups; play the Slav
  Defense against 1.d4 and c4.
- Keep game positions between moves 3 and 9. Theory positions may go
  substantially deeper.
- Let me move pieces on a real board and give me three wrong legal tries.
  Illegal moves should not consume a try.
- Grade against the repertoire book and accept every saved book continuation,
  even when Stockfish ranks another move first. Use Stockfish to explain and
  compare moves, not as the single answer key.
- After completion, show the accepted continuation, engine comparisons, and,
  for a game sample, the move I played and the source game.
- Remember prior positions and rotate across both colours and opening families.

## Chess opening names

Sample five distinct named positions daily, each on its own page, at varied
depths from the CC0 Lichess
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
per mobile page, with its source and separate reveals for a hint and the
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
- `https://huggingface.co/blog`
- `https://www.alphaxiv.org/`

Select work relevant to NLP, generative models, and image generation. Summarise
the problem, the main idea, important results, and why the work matters. Avoid
repeating previously covered research.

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
  solutions to new selections only. Preserve the statements, render math
  with KaTeX and keep the saved set available while waiting.
- Carry unopened problems forward. Opening a solution counts as completion.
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
