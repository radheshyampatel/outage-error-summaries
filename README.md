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

## Run

Needs Python 3.10 or newer. There are no other packages to install.

```bash
python3 summarize.py data/uber_replayed_outage_error_logs.csv
python3 find_cause.py data/uber_replayed_outage_error_logs.csv OUT-01
python3 -m unittest discover tests
```

To get the model's answer, copy `.env.example` to `.env` and add your OpenRouter key. Without a key, the facts and the rule's pick are still shown.

Add `--output summaries/error_summaries.csv` to save the summary as a CSV file too. The current result is in [summaries/error_summaries.csv](summaries/error_summaries.csv).

The log in `data/` is a replayed practice export, not live data. Apart from that log and its summary, Git ignores CSV and Excel files.
