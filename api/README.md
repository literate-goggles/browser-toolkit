# Daily and sandbox FastAPI backend

One Python service backs the static Next.js site. It prepares and remembers the
daily morning digest, keeps the shared vocab bans API, and runs the server-only
IELTS pipelines proxied by `sandbox.chebakov.me`.

## Endpoints

| Method   | Path                                                   | Purpose                                                                  |
| -------- | ------------------------------------------------------ | ------------------------------------------------------------------------ |
| `GET`    | `/auth/login`                                          | Start Google OpenID Connect with state, nonce, and PKCE                  |
| `GET`    | `/auth/callback/`                                      | Verify Google identity and issue the private-site session                |
| `GET`    | `/auth/check`                                          | Validate the signed session for nginx `auth_request`                     |
| `GET`    | `/auth/logout`                                         | Clear the shared daily/sandbox session                                   |
| `GET`    | `/api/health`                                          | Service and provider-key readiness                                       |
| `GET`    | `/api/daily`                                           | Return today's cached digest, generating it when stale                   |
| `GET`    | `/api/daily/orwell-reader`                             | English chapters, with Russian translations and glosses for the first three |
| `GET`    | `/api/daily/french-reader`                             | French sentences with both Russian translations and word glosses |
| `GET/PUT` | `/api/daily/bookmark`                                 | Daily position, or permanent book positions (`?book=orwell` or `?book=true` for French) |
| `GET`    | `/api/daily/math`                                      | Return up to 20 exercises, solutions and catalog progress                   |
| `GET`    | `/api/daily/spending?month=YYYY-MM`                      | Show daily model and feature totals for a month (default current)         |
| `POST`   | `/api/daily/math/problems/{problemId}/solution-opened` | Save that a worked solution was opened                                   |
| `POST`   | `/api/daily/math/problems/{problemId}/{skip or broken}` | Defer for 14 days or quarantine a card, without completing it            |
| `GET`    | `/api/daily/opening-names/pages`                       | Five distinct opening positions with choices fixed for the local day     |
| `GET`    | `/api/daily/opening-names`                             | Sample a named Lichess opening position and optional book continuation   |
| `GET`    | `/api/daily/riddles`                                   | Return today's three Russian and three English riddles                   |
| `GET`    | `/api/daily/timers`                                    | Return today's focus timers and accumulated totals                       |
| `POST`   | `/api/daily/timers/{activityKey}/start`                | Irreversibly start today's 25-minute activity                            |
| `GET`    | `/api/daily/concepts`                                  | Return due and upcoming active-recall concepts                           |
| `POST`   | `/api/daily/concepts`                                  | Save a concept and schedule its first recall                             |
| `POST`   | `/api/daily/concepts/{conceptId}/reviews`              | Save a remembered/not-yet result and reschedule it                       |
| `DELETE` | `/api/daily/concepts/{conceptId}`                      | Remove an active concept and its recall history                          |
| `GET`    | `/api/vocab/bans`                                      | Fetch all shared vocab bans                                              |
| `POST`   | `/api/vocab/bans/<sourceId>`                           | Ban `{ "word": … }`                                                      |
| `DELETE` | `/api/vocab/bans/<sourceId>`                           | Clear one source                                                         |
| `DELETE` | `/api/vocab/bans/<sourceId>/<word>`                    | Unban one word                                                           |
| `POST`   | `/api/ielts/topic`                                     | Generate a Speaking Part 1, 2, or 3 topic with GPT-6.1 Terra             |
| `POST`   | `/api/ielts/topic/audio`                               | Read a speaking topic with a random OpenAI voice in a British accent             |
| `POST`   | `/api/ielts/transcribe`                                | Transcribe audio and assess audible delivery with OpenAI                 |
| `POST`   | `/api/ielts/evaluate`                                  | Combine transcript and audio evidence into band-7.5 feedback             |
| `POST`   | `/api/ielts/writing/topic`                             | Generate Academic visuals, General Training letters, or Task 2 essays    |
| `POST`   | `/api/ielts/writing/evaluate`                          | Evaluate, minimally rewrite for band 7.5, and save the completed attempt |

Speaking prompts are never rendered as text. The backend selects a random
OpenAI voice and requests a British accent for the complete question via
`gpt-realtime-2.1-mini` over a server-side WebSocket. The browser plays it once, then starts
microphone recording and the answer timer together when playback ends. It
converts the completed recording to 16 kHz mono WAV, then calls
transcription/audio assessment and final evaluation separately so it can show
the real pipeline stage and retry evaluation without uploading audio again.
Recordings are not persisted by the backend. GPT-4o Transcribe produces the
text, GPT-Audio-1.5 listens for pronunciation, rhythm, intelligibility, and
naturalness, and GPT-6.1 Terra produces structured IELTS feedback plus a complete
band-7.5 response rewritten with the smallest necessary changes.
Provider-backed routes have a small per-IP, in-memory hourly limit as a second
cost ceiling behind the private-site authentication layer.

Google sign-in uses the server-side authorization-code flow with a signed
anti-CSRF state value, PKCE, an OpenID Connect nonce, and cryptographic ID-token
validation. Only the configured verified email is accepted. The resulting
30-day HMAC-signed session is stored in a `Secure`, `HttpOnly`, `SameSite=Lax`
cookie scoped to `.chebakov.me`, allowing nginx to protect both the daily site
and its sandbox IELTS routes without exposing Google tokens to JavaScript.

The concept-memory routes and SQLite history are retained for data preservation,
but the homepage panel and automatic question-generation worker are disabled.

Opening-name practice downloads and caches the official Lichess
`chess-openings` `a.tsv` through `e.tsv` source files. Only exact named
positions are sampled, so a deeper variation is never shown before its defining
moves have occurred. Sample at 4–40 plies. The first four pages cover shallow,
medium and deeper openings, with a fifth for a named position beyond 22
plies when available. Each response includes the exact name and plausible randomized
alternatives for automatic multiple-choice scoring; correct positions remain in
the sampling pool. When child lines exist, some drills also accept every
represented next book move on the interactive board.

The first riddle request per Daily edition saves six IDs in one
SQLite transaction. The sampler uses the least-served questions first, then
prefers different answers (including a 30-day cooldown), difficulty levels
and books. It relaxes these preferences when a pool runs low. Back up
`api/riddles.sqlite3`: it holds the reviewed library, draw history and batch
state. Fresh databases start with 24 examples from `api/resources/riddles.json`.

To rebuild the full pool from the editions listed in
`/home/literategoggles/data/share/riddles/README.md`, install
`scripts/requirements-riddles.txt`, Tesseract with Russian language data and
`djvutxt` (djvulibre-bin). From the repository root:

```sh
python scripts/build_riddles.py /home/literategoggles/data/share/riddles
```

This only extracts and counts candidates. OCR is cached in
`api/resources/riddle_ocr/`. Append `--submit` for one **paid** OpenAI Batch
review per database using `OPENAI_TEXT_MODEL` (default GPT-6.1 Terra).
Run `python scripts/build_riddles.py --collect` to poll and import results.
Collection records usage under `riddles` and never submits a new job.
Normal requests need neither the books nor OpenAI.

Every successful writing evaluation is durably stored in
`api/ielts_writing.sqlite3`. Each row contains the complete task, original
response, elapsed time, word count, four criterion bands, full structured
feedback, and the minimally changed band-7.5 rewrite. Retry requests for the
same topic and unchanged response update the same deterministic attempt rather
than creating duplicates. Essay contents are not exposed through a public
history endpoint; the stored structured fields are ready for a future private
progress view.

Research runs independently via OpenAI Batch. Discover once per day; never
preselect future editions. Keep `api/.batches/runs/` (inputs and paid jobs)
separate from `editions/` (published selections and optional editorials).
Each morning draw up to ten unseen reviews, excluding the day's Rewind.
Late selections advance in a separate review-only Batch under `carry/`, independent of today's Terra selection. Completed reviews and previous
prepaid runs remain eligible. Successful negative decisions live in
`api/.batches/rejected.json`, keyed by ID with version and content digests for missing metadata. The 30-second poller
drains expired jobs without submitting new requests for those dates. An interrupted
submission is reconciled by metadata. Missing or invalid rows get at most one
retry; publication does not wait for the editorial. The API distinguishes
pending, empty, failed, ready and legacy reports. No synchronous fallback.

Set each prefix's `_MODEL` and `_REASONING` independently in the environment:
`OPENAI_RESEARCH_SELECTION` and `OPENAI_RESEARCH_EDITORIAL` default to
`gpt-6.1-terra`, low; `OPENAI_RESEARCH_REVIEW` and `OPENAI_REWIND_REVIEW`
default to `gpt-6.3-astra`, xhigh. The selection sees available abstracts
from Hugging Face Papers, alphaXiv and Hugging Face Blog in that priority order.
arXiv supplies metadata, excerpts and permitted CC BY/CC0 raster figures.
Up to three captioned images accompany a review request. The chosen figure and
validated visual ship with the edition; interactions run locally. Rewind's
hand-authored examples in `illustrations.json` are merged at packaging time.
Tables may supply one row heading per row in `rowLabels`. Math hint and solution
visuals use this same contract. Worked solutions support 1-30 steps; numbered
subparts must have their own labeled derivations before publication. Scenes combine a bounded
set of marks with numeric postfix expressions, sliders, readouts and step frames.
Validation lives in `visuals.py`; React renders SVG locally. No per-click model cost.

The [Rewind](../RESEARCH_REWIND_2026.md) is already built. The API appends
one static issue by edition date independently of the cached digest. To rebuild
from curated sources, run `python -m api.scripts.prepare_rewind` (paid Batch
if no saved results), then `python -m api.scripts.package_rewind` from the root.
Rewind never affects discovery or feedback.

The archive in `daily.json` retains versions,
findings and discovery strategies. Previously seen IDs without historical
version metadata stay suppressed. Explicit feedback in `reader.sqlite3`
adjusts normalized area weights (last 100 votes, bounded to 0.5-2x the prior
before normalization); the latest 20 titles also inform semantic selection.

Free car images are resolved separately through
Wikipedia's PageImages API, so the model never supplies image URLs. The result
and persistent non-repetition history are stored in `api/daily.json`. A
background scheduler starts the new edition at 02:00 UTC year-round. The first
request after the cutoff is a fallback if the scheduled refresh has not finished.
Research, Rewind, maths, French cards, chess, riddles, timers and reader
bookmarks use the same cutoff. Spending retains calendar days in `DAILY_TIMEZONE`.

The same digest fetches the complete "Русские пословицы" and alphabetical
"English proverbs" Wikiquote pages at daily creation time, extracts their
top-level proverb entries, and samples three unseen entries from each large
pool. GPT-6.1 Terra then adds an opposite-language translation, a concise
meaning, and a careful origin or usage note. Source wording and identifiers
remain server-controlled, so the model cannot replace the sampled proverb.
Selection history is stored alongside the digest in `api/daily.json`.

The private spending page uses `api/spending.sqlite3`. Each metered response
records a deduplication ID, local date, model, feature, token counts, Batch flag
and estimated USD in billionths of a dollar. Prices in `api/spending.py` come
from the [OpenAI model pages](https://developers.openai.com/api/docs/models).
Update those rates for future calls when prices change. Reasoning is included
in output, and cached reads, cache writes and speech use separate rates.
Unknown prices or missing usage are flagged. Estimates exclude credits,
historical calls before tracking began, other apps sharing a key and requests
whose responses never reached the app. No billing credentials are needed.

### Math exercise catalog

Back up **both** `api/math_catalog.sqlite3` (private reviewed statements,
levels, source locators, completions, skips, quarantines and review jobs)
and `api/math_daily.json` (current/queued cards and frozen batch selections).
The deployed database is not checked in. The starter file supplies selected
Kaczor & Nowak I exercises and explicitly adapted cases based on the authors'
[companion design examples](https://github.com/ML-SystemDesign/MLSystemDesign/tree/main/Design_Doc_Examples).
The companion is not the full Manning book. The two Zorich PDFs are the
2019 editions; Demidovich is the 2021 edition. The Google Books preview is
not an exercise source. To expand Kaczor & Nowak, put the text-layer AMS
volume I PDF at `api/resources/math_sources/kaczor-nowak-analysis-I.pdf`.

Run from the repository root with API dependencies, PyMuPDF and the site's
Node dependencies installed:

```sh
python api/scripts/download_math_sources.py
python api/scripts/index_math.py
python api/scripts/index_math.py --only demidovich --pages 20 --submit
python api/scripts/index_math.py --collect
python api/scripts/index_math.py --validate
```

With no action the indexer reports available source pages/groups. Only
`--submit` pays for extraction: GPT-6.1 Terra via Batch, limited to
`--pages` per selected source. Poll with `--collect` until complete. The
database tracks submitted pages and prevents concurrent submissions.
Usage appears under `math_catalog`. A page may yield no usable exercises.
PDF bookmarks, exercise headings and edition-specific ranges locate
pages for visual transcription. The two reader indexes use numbered text.
For number-first recovery, put the [Nauka 1980 scan](https://www.mathprofi.com/uploads/files/2062_f_41_kniga-zadach-zubkova.pdf)
in `api/resources/math_sources/sevastyanov-1980.pdf`. The page map is tied
to that exact edition. Run `python api/scripts/index_math.py --recover`
to count omissions across UC Davis (including three exams), ESL, Bishop
and the probability collection. Add e.g. `--only sevastyanov --pages 5 --submit`
to review five groups, then collect as above. Recovery joins continuations,
fetches referenced material and stores required illustration crops with
the review outcome. The SQLite `recovery` table tracks accepted IDs and
rejection reasons; subsequent runs skip both. Ambiguous problems are
excluded; local checks filter duplicates, missing references and KaTeX failures.
This is automated review, not a guarantee of perfect transcription.

The daily draw fills up to 20 numbered pages across the whole catalog.
Carryovers retain their pages. Only unfinished exercises are eligible.
Balance subjects first, then weight by remaining inventory, level and
topic diversity. The final progress page estimates days remaining at
20 completions per day. The exercise and source are frozen
before submission. Astra (extra-high reasoning, Batch) supplies only
teaching material, never the displayed statement. Invalid exercises are
quarantined. Never invent replacements for gaps.
Unopened cards persist across dates unless explicitly set aside.
Pre-catalog cards without a book or exercise ID are discarded on load.
Only their empty pages are refilled, even for an otherwise current set.
Coverage counts unique completed IDs out of eligible catalog entries, not
every exercise printed in the book. While a math batch is pending, the scheduler
and any page displaying the previous set check every 30 seconds.
Pending jobs resume across restarts;
only missing or invalid groups of up to three problems are retried, at most once.

Daily focus sessions are stored in SQLite at `api/daily_timers.sqlite3` by
default. SQLite is built into Python, so no separate database daemon or package
is required. The API owns the start and end timestamps: reloading or closing
the page cannot pause a running timer. The schema keeps activity, local date,
duration, start, scheduled end, and completion timestamps for later totals,
streaks, and calendar statistics. Only one focus timer may run at once, and
each activity can be completed once per Daily edition.

## Setup

From the repository root:

```sh
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt -r api/requirements.txt
```

The repository-root `.env` is loaded by both the app and systemd unit:

```dotenv
OPENAI_API_KEY=...
GOOGLE_OAUTH_CLIENT_ID=...
GOOGLE_OAUTH_CLIENT_SECRET=...
GOOGLE_OAUTH_REDIRECT_URI=https://daily.chebakov.me/auth/callback/
AUTH_ALLOWED_EMAIL=you@example.com
AUTH_SESSION_SECRET=<at-least-32-random-characters>

# Optional overrides
OPENAI_TEXT_MODEL=gpt-6.1-terra
OPENAI_MATH_MODEL=gpt-6.3-astra
OPENAI_TEXT_REASONING_EFFORT=low
OPENAI_TRANSCRIPTION_MODEL=gpt-4o-transcribe
OPENAI_AUDIO_MODEL=gpt-audio-1.5
OPENAI_TTS_MODEL=gpt-realtime-2.1-mini
DAILY_TIMEZONE=UTC
DAILY_TIMERS_DB_FILE=api/daily_timers.sqlite3
CONCEPT_MEMORY_DB_FILE=api/concept_memory.sqlite3
IELTS_WRITING_DB_FILE=api/ielts_writing.sqlite3
CHESS_OPENING_NAMES_CACHE_FILE=api/chess_opening_names.json
```

A repository-root `.env` supplies the server-only OpenAI key without exposing
it to the statically exported site. `CREDENTIALS_ENV_FILE` remains supported
for a separately managed credential file.

For local development:

```sh
cd api
../.venv/bin/uvicorn main:app --host 127.0.0.1 --port 3011 --reload
```

## Production

The systemd unit remains named `daily-vocab-bans.service` for a no-downtime
migration from the former Node service, but now launches FastAPI:

```sh
cd ~/Projects/dotfiles
sudo make services
sudo make nginx

sudo systemctl status daily-vocab-bans
sudo journalctl -u daily-vocab-bans -f
```

Runtime bans remain in `api/bans.json`; the daily digest lives in
`api/daily.json`; the math set lives in `api/math_daily.json`. Timer history lives in
`api/daily_timers.sqlite3`; completed writing attempts live in
`api/ielts_writing.sqlite3`; concept recall state and history live in
`api/concept_memory.sqlite3`. All runtime files are excluded from git.
