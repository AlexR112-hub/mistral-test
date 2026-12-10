# Jobhunter Agent

A local-first job-hunting agent for Romania (customer support, business
administration, strategy, and operations leadership roles). Runs on any Mac,
scores postings with a local MLX model served by OMLX, and delivers a daily digest.
Nothing leaves your machine except the job listings it fetches.

## How it works

1. **Fetch** — pulls postings from enabled sources:
   - `remotive` (public API, customer-support category)
   - `weworkremotely` (RSS)
   - `greenhouse` / `lever` (public board APIs, no key needed)
   - `ejobs`, `bestjobs`, `hipo` (Romanian boards; parses JSON-LD from listing pages)
2. **Dedupe** — SQLite with a stable content hash, so repeated runs only see truly new jobs.
3. **Prescreen** — keyword + location + title rules filter out most noise for free.
4. **Score** — your local LLM served by OMLX (`scoring.local`, default
   `model: auto` which uses whatever model the server has loaded) rates fit 0–100 and returns
   a verdict (`apply` / `watch` / `skip`) plus reasons, contract type, and languages.
5. **Digest** — a markdown file in `digests/`, optionally pushed to Telegram and email.

## Install

Requirements: macOS, Python 3.10+, and a local OpenAI-compatible model
server — default config targets OMLX on `http://127.0.0.1:8000` (LM Studio,
vLLM, or Ollama's OpenAI endpoint work too).

```bash
git clone <this-repo> jobhunter-agent && cd jobhunter-agent
./install.sh
```

The installer copies the project into `/Users/javris/mistraljobhuntertest`
(override with `JOBHUNTER_INSTALL_DIR=/some/path ./install.sh`), creates the
virtualenv and data directories there, probes your local model server
(`scoring.local.url`, default OMLX on port 8000), smoke-tests your configured sources, and (optionally) installs a launchd schedule so the
agent runs every `schedule.interval_hours`.

## Configure

Edit `config.yaml`:

- `profile` — target titles (split into `titles_apply` and `titles_watch`),
  locations, languages, must-have keywords, dealbreakers, and `resume_file`
  (copy `resume.md.example` to `resume.md` and personalize it).
- `sources` — enable/disable fetchers, set search queries for the Romanian
  boards and company slugs for Greenhouse/Lever.
- `scoring` — local model server (OMLX), fallback provider, apply threshold, per-run scoring cap.
- `notify` — set `enabled: true` and export the referenced env vars to receive
  digests via Telegram (`JOBHUNTER_TG_TOKEN`, `JOBHUNTER_TG_CHAT`) or email.

## Run

```bash
source .venv/bin/activate
python -m jobhunter --config config.yaml test-sources   # check each source
python -m jobhunter --config config.yaml run-dry        # fetch + prescreen only
python -m jobhunter --config config.yaml run            # full pipeline
```

Logs land in `data/agent.log` when run via launchd. Open `data/jobs.db` with
any SQLite browser to review history and scores.

## Scoring and fallback behavior

Scoring is local-first. For every job that passes the prescreen, the agent:

1. Sends the scoring prompt to your local model server (OMLX) via its
   OpenAI-compatible `/v1/chat/completions` endpoint; with `model: auto` it
   asks the server for its loaded model id.
2. If the server answers, the verdict is recorded in SQLite — the job never leaves your machine.
3. If the server is unreachable, times out, or returns unparseable output, and
   `scoring.cloud_fallback` is set (`mistral` or `groq`) and the matching API
   key is exported (`MISTRAL_API_KEY` / `GROQ_API_KEY`), the same prompt is
   sent to that cloud provider and scored there.
4. If both fail, the job simply stays unscored in the database and is retried
   automatically on the next scheduled run — nothing is lost.
5. `scoring.max_score_per_run` caps how many jobs are scored per run, so a
   large backlog drains gradually across runs instead of hammering the model.

`cloud_fallback` is set to `mistral` by default. The agent loads the API key
at startup from either `.env` in the install directory or `~/.jobhunter.env`
(first source wins; existing environment variables take precedence):

```bash
cd /Users/javris/mistraljobhuntertest
cp .env.example .env
# then edit .env and paste your key from https://console.mistral.ai
```

`.env` is git-ignored and never committed. This also works under launchd —
no `launchctl setenv` needed. To switch to Groq instead, set
`cloud_fallback: groq` and put `GROQ_API_KEY=...` in `.env`. The fallback
only triggers on failure, never routinely — with OMLX running normally,
no job data leaves your machine.

## Notes on the Romanian boards

These boards have no official public API, so the scrapers read each site's
own embedded data (verified live):

- **eJobs** — parses the server-rendered job cards (`b2c-job-card` markup).
- **BestJobs** — parses the `__NEXT_DATA__` JSON blob (titles, companies,
  locations, salaries, work mode).
- **Hipo** — renders its result list with JavaScript, so the HTTP-only parser
  usually returns nothing; it is disabled-by-disappointment: keep it in the
  config only if you add a headful-browser fetcher later.

If a board redesigns its pages, only `jobhunter/sources/scraper_ro.py` needs
updating. Run those sources at a modest cadence (daily) and keep the default
User-Agent string so requests are identifiable.

## Tests

```bash
python -m pytest tests/ -q
```
