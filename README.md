# LiterateGoggles

LiterateGoggles is a personal browser toolkit for tweaking the way websites look and behave. It starts with small conveniences—like hiding LeetCode difficulty badges so you can focus on solving the problem—and invites you to grow a collection of similar experiments for any site you use.

## daily.chebakov.me

The repository also contains a personal morning dashboard built with a static
Next.js/React frontend and a FastAPI backend. The dashboard and its sandbox
IELTS routes are protected by Google OpenID Connect and a single verified-email
allowlist; OAuth tokens and application sessions remain server-side or in
secure `HttpOnly` cookies.

The homepage is a full-screen reader on desktop and mobile. After the cover,
it opens with the maths and ML problem set, progress and research, followed by
chess, cars, riddles and the humanities. Click or tap
the edges to turn pages. Daily and both books also support the left and
right arrow keys and show side buttons on desktop. The center
toggles the page menu. Page turns sync across signed-in devices on open,
focus and reconnect. Offline turns are saved locally; the latest turn wins.
The shared SQLite bookmark resets with the UTC edition.

Install Daily from the browser or the reader menu where supported. The app
includes shortcuts to French, chess and math. Daily reads the live edition without
an offline download. Research and Rewind keep distinct, stable paper bookmarks
even when later reviews reorder the pages. Only the manifest, app icons and service worker need public nginx routes in
addition to the favicons. Keep the reader HTML and APIs behind Google auth.

The private [1984 reader](https://daily.chebakov.me/orwell-reader/) and
[French reader](https://daily.chebakov.me/french-reader/) open in text-only
mode. Tap the left or right third to turn a page, the center to show controls
and Russian word glosses, and RU for the sentences. The chapter selector
and page slider navigate the book. Chapter openings and endings are marked
even with the controls hidden. Each book syncs its own word position
across devices and keeps it across edition changes.

The French reader uses
Chapter 1 of the [Vivlio preview](https://shop.vivlio.com/product/9781781101032_9781781101032_10066/harry-potter-a-lecole-des-sorciers).
Each sentence has natural and literal Russian translations in the RU panel,
alongside voice and speed controls. The reader automatically caches Chapter 1 and
the selected voice on this device until sign-out or browser eviction. Check
the RU panel for offline readiness before disconnecting. Preloading only
downloads existing recordings; missing ones can be made on first play online.
Run `.venv/bin/python api/scripts/prepare_french_audio.py` to prepare all
three voices once at normal speech rates. Back up `api/reader.sqlite3`
for bookmarks, text, translations and audio. To provision a new instance,
run `.venv/bin/python api/scripts/prepare_french_reader.py --translate`
once (uses the configured OpenAI API and skips translated rows).

To import the supplied Orwell EPUB, run
`.venv/bin/python -m api.scripts.prepare_interlinear "/path/to/book.epub"`
from the repository root to preview the counts. Use `--import-only` for
the English text alone, or `--submit` to import and prepare
word glosses for Part One, Chapters 1-3 and the existing French chapter via
GPT-6.1 Terra Batch, plus Russian sentence translations for Orwell. Repeating
the same command resumes the saved job under `api/.batches/`. Use
`--chapters 4 5 6 --submit` for the next three Orwell chapters only. Numbers
are one-based in book order; already translated chapters are skipped. Keep
the EPUB and database out of Git and static assets.

The homepage follows [DAILY.md](./DAILY.md) and combines:

- [AI spending](https://daily.chebakov.me/spending/) by day, model, and feature,
  available in the header and reader controls;
- direct access to English vocabulary and a 1,000-word French A1 quiz on
  `daily.chebakov.me`, plus speaking and writing practice hosted exclusively on
  `sandbox.chebakov.me`, with audio-only speaking prompts read by random
  OpenAI voices using a British accent;
- three Russian and three English riddles from nine books, with hints,
  explained answers and source references. The daily selection and library
  live in `api/riddles.sqlite3` and require no daily model calls;
- bilingual "on this day" history from English and Russian Wikipedia;
- three Russian and three English sayings sampled at daily creation from the
  full Wikiquote collections, with OpenAI-generated translation, meaning, and
  usage notes;
- up to ten personalized research reviews across Hugging Face Papers,
  alphaXiv and Hugging Face Blog, with a short editorial and 1-3 stars. Use "More like this" or "Less like this"
  to tune future editions; press the same button again to undo;
- [2026 Research Rewind](RESEARCH_REWIND_2026.md): five extra pages after research
  each day from January 2 through January 8, 2027 (02:00 UTC rollover). Research and maths
  support custom interactive illustrations and local interactive examples;
- 20 daily math and ML problem pages drawn from a numbered exercise
  catalog and labeled system design cases. See daily and overall progress, open a
  solution to complete a problem, skip for 14 days or report broken items;
- server-enforced 25-minute English- and Russian-reading timers, with a
  completion chime and durable SQLite history for future statistics;
- five daily chess opening pages with random-depth positions from
  Lichess's CC0 opening dataset, with automatic scoring, repeatable positions,
  optional movable-board continuation bonuses, and local progress;
- short introductions to important car models;
- public-domain Russian poetry for memory practice.

FastAPI starts the daily refresh at 02:00 UTC year-round, with a first-visit
fallback after the cutoff. The generated digest and selection
history persist in `api/daily.json`, preventing research, sayings, cars, and
poetry from repeating across restarts. All LLM generation uses
OpenAI GPT-6.1 Terra through the Responses API; the problem studio keeps
GPT-6.3 Astra with extra-high reasoning via OpenAI Batch and stores progress in
`api/math_daily.json` and `api/math_catalog.sqlite3`. Provider credentials remain server-side.

Successfully evaluated IELTS writing attempts are saved in
`api/ielts_writing.sqlite3`, including the original response, timing, criterion
scores, feedback, and a minimal-change band-7.5 rewrite. This durable structure
is ready for future progress charts without exposing essay history publicly.
The French beginner ranking and simple pronunciation spellings are adapted
from the [Vocabcraft French A1 deck](https://vocabcraft.com/decks/french),
licensed under CC BY-SA 4.0. Russian meanings, distractors, and short examples
are generated with GPT-6.1 Terra; pronunciation playback uses the browser's
standard French voice.

See [api/README.md](./api/README.md) for local and production setup.

## What it can do today

- Read a single ChatGPT answer in fullscreen, including its original equations, tables and code.
- Close the Alice AI sidebar when `mail.yandex.ru` opens. You can reopen it later in the same tab.
- Block Twitch and Kick pages and embedded players on `twitch.tv`, `kick.com` and their subdomains, even when the toolkit is paused.
- Strip rank/file coordinate overlays from Aimchess chessboards when you'd rather rely on intuition.
- Hide LeetCode problem difficulty labels until you want to see them.
- Block Chess.com with a full-screen reminder once you've already played more than three games in a day.
- Pause optional tweaks with the global switch.
- Offer a simple registry (`src/js/features.js`) where new ideas can be added without touching the rest of the codebase.

## Install from source

1. Clone this repository.
2. Install dependencies: `npm install`.
3. Build the extension: `npm run build`.
4. Open Chrome (or any Chromium-based browser) and navigate to `chrome://extensions/`.
5. Enable **Developer mode**.
6. Click **Load unpacked** and pick the `dist` folder from this project.

## ChatGPT fullscreen reader

Press **Ctrl+Shift+F** on ChatGPT to read the latest answer from the top, even when its button is offscreen. On Mac, use the **Control** key. To choose a different reply, click the four-corner icon beside **Copy** under it.

Press **Esc** to return to the conversation or move the pointer to the upper-right corner to reveal the exit button. The reader requests native fullscreen. If Chrome declines, the answer fills the tab. The reader follows the global switch.

After updating an existing install, reload LiterateGoggles at `chrome://extensions/` and refresh your ChatGPT tabs.

## Development workflow

- Build once: `npm run build`
- Build and watch for changes: `npm run watch`
- Package a zip for distribution: `npm run zip`
- Test the reader after a build by opening [the local test page](tests/chatgpt-fullscreen.html) in Chrome. It checks button placement, new replies, the keyboard shortcut and cleanup. Press **Ctrl+Shift+F** to check scrolling and exit.

## Adding your own tweaks

1. Open `src/js/features.js`.
2. Add a new entry to `LITERATEGOGGLES_FEATURES` with:
   - a unique `id`,
   - a `name`,
   - a `storageKey` and `description` if the feature needs its own popup toggle,
   - an `appliesTo(location)` function to limit where it runs,
   - `onEnable`/`onDisable` hooks to apply your changes.
3. Update `src/css` or `src/js` to include any styles or scripts your feature needs.
4. Run `npm run build` (or `npm run watch`) and reload the unpacked extension.

Features without a `storageKey` follow the global switch and have no popup entry. The always-on Twitch and Kick block uses the static Chrome rules in `public/rules/`.

## License

MIT
