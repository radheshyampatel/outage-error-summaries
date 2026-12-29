# Outage error summaries

A Python project that turns replayed outage error logs into one summary row per service, for each outage.

**Status:** project setup only. The summary logic is not written yet.

## Summary rules

1. **Rows counted:** keep only rows where `severity` is `ERROR` or `FATAL`. Drop `WARN` and `INFO` before any counting, even though they carry error codes and HTTP statuses.
2. **Count:** one count per service, covering `ERROR` and `FATAL` together.
3. **Grouping:** one row per `outage_id` and `service`.
4. **Order:** within each outage, by first `ERROR` or `FATAL` time, earliest first. Ties go to the service with more errors.

Failing first is a clue to the cause, not proof.

## Run

Needs Python 3.10 or newer. There are no other packages to install.

```bash
python3 summarize.py data/uber_replayed_outage_error_logs.csv
python3 -m unittest discover tests
```

The log in `data/` is a replayed practice export, not live data. Git ignores all other CSV and Excel files.
