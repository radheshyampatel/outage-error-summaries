# Outage error summaries

A Python project that turns replayed outage error logs into one summary row per service, for each outage.

**Status:** the current log only contains `OUT-01`. The script groups by `outage_id`, so it can also handle a log with more outages.

## Start the web page

```bash
git clone https://github.com/radheshyampatel/outage-error-summaries.git
cd outage-error-summaries
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export OPENROUTER_API_KEY="paste-your-key-here"
python3 -m outage_pager.web
```

Open http://127.0.0.1:8000, choose an outage and click **Run**. Press **Ctrl + C** in the terminal to stop.

- If port 8000 is busy, add `--port 8001` and open that port instead.
- The model id is in `settings.json`. To use another one, change it there or set `OPENROUTER_MODEL`.
- The log is `data/uber_replayed_outage_error_logs.csv`. It only holds OUT-01, so the other outages show as not paged.

OUT-01 screenshot and comparison with the brief: [reports/web-page-note.md](reports/web-page-note.md)

## Presentation

- Slides: [presentation/outage-pager-slides.pdf](presentation/outage-pager-slides.pdf)
- Script: [presentation/presentation-script.md](presentation/presentation-script.md)

## Summary rules

1. **Rows counted:** keep only rows where `severity` is `ERROR` or `FATAL`. Drop `WARN` and `INFO` before any counting, even though they carry error codes and HTTP statuses.
2. **Count:** one count per service, covering `ERROR` and `FATAL` together.
3. **Grouping:** one row per `outage_id` and `service`.
4. **Order:** within each outage, by first `ERROR` or `FATAL` time, earliest first. Ties go to the service with more errors.

Each summary row also shows the service's most common error code. If codes tie, it shows the one that appeared first.

Failing first is a clue to the cause, not proof.

## Cause finder

`find_cause.py` picks the service with the earliest `ERROR` or `FATAL` in an outage, never the one with the most log lines. It then asks a model on OpenRouter to weigh the same facts, without telling it the rule's pick, and reports whether they agree. Early `WARN` rows from linked services are shown separately and never affect the pick.

Result so far: [reports/OUT-01-note.md](reports/OUT-01-note.md)

## Outage pager

`outage_pager` prints one page per outage: the likely cause, earliest error, upstream link, top error code, owning team and time taken. The team comes from `team_map.json`; unknown services go to `fallback` and the page says they are unmapped.

The rule picks the cause. The model is a second opinion: if it disagrees or doesn't answer within 40 seconds, the page still goes out and says so. An outage with no errors in the log gets a "NOT PAGED" message, and the command exits with code 1.

Result so far: [reports/pager-note.md](reports/pager-note.md)

The web page and the command line use the same code in `outage_pager`. The two pager output files in `reports/` were saved before the team map changed, so they show the older team names.

## Run

Needs Python 3.10 or newer. There are no other packages to install.

```bash
python3 summarize.py data/uber_replayed_outage_error_logs.csv
python3 find_cause.py data/uber_replayed_outage_error_logs.csv OUT-01
python3 -m outage_pager data/uber_replayed_outage_error_logs.csv OUT-01
python3 -m unittest discover tests
```

Leave out `OUT-01` to run the pager on OUT-01 to OUT-06.

The OpenRouter key is read only from the `OPENROUTER_API_KEY` environment variable. To set it from a file, copy `.env.example` to `.env`, add your key, then load it into your terminal:

```bash
set -a; source .env; set +a
```

Without it, the facts and the rule's pick are still shown.

Add `--output summaries/error_summaries.csv` to save the summary as a CSV file too. The current result is in [summaries/error_summaries.csv](summaries/error_summaries.csv).

The log in `data/` is a replayed practice export, not live data. `data/practice_six_outages.csv` adds made-up rows for OUT-02 to OUT-06, marked `PRACTICE`, to show the pager handling six outages. Git ignores all other CSV and Excel files, apart from the saved summary.
