# Outage error summaries

A Python project that turns replayed outage error logs into one summary row per service, for each outage.

**Status:** the current log only contains `OUT-01`. The script groups by `outage_id`, so it can also handle a log with more outages.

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

`outage_pager` prints one page per outage: the likely cause, earliest error, upstream link, top error code, owning team and time taken. The team comes from `team_map.json`; unknown services go to `fallback`.

The rule picks the cause. The model is a second opinion: if it disagrees or doesn't answer, the page still goes out and says so. An outage with no errors in the log gets a "NOT PAGED" message, and the command exits with code 1.

Result so far: [reports/pager-note.md](reports/pager-note.md)

A web page can use `load_team_map`, `read_logs`, `build_page` and `format_page` from the same package.

## Run

Needs Python 3.10 or newer. There are no other packages to install.

```bash
python3 summarize.py data/uber_replayed_outage_error_logs.csv
python3 find_cause.py data/uber_replayed_outage_error_logs.csv OUT-01
python3 -m outage_pager data/uber_replayed_outage_error_logs.csv OUT-01
python3 -m unittest discover tests
```

Leave out `OUT-01` to run the pager on OUT-01 to OUT-06.

The OpenRouter key and model id are read from environment variables only. To set them, copy `.env.example` to `.env`, add your key, then load it into your terminal:

```bash
set -a; source .env; set +a
```

Without them, the facts and the rule's pick are still shown.

Add `--output summaries/error_summaries.csv` to save the summary as a CSV file too. The current result is in [summaries/error_summaries.csv](summaries/error_summaries.csv).

The log in `data/` is a replayed practice export, not live data. `data/practice_six_outages.csv` adds made-up rows for OUT-02 to OUT-06, marked `PRACTICE`, to show the pager handling six outages. Git ignores all other CSV and Excel files, apart from the saved summary.
