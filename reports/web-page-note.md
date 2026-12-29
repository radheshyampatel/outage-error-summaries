# Web page: OUT-01 against Jay's brief

**Comparison:** The OUT-01 page has all seven fields the brief asks for, and its team and contact (Maps & ETA, Tomas Lindqvist) match the brief's team map for `eta-routing`.
**What changed because of it:** the first version used a made-up team name and had no contact or city, so the team map and page were updated. The rule that picks the first service to fail was kept.

![OUT-01 on the web page](OUT-01-web-page.jpg)

## Claude Code prompt excerpt

> Build a web page for the outage pager in this repo. It must call the existing outage_pager package. Don't copy the routing logic.
>
> - Let me choose any outage from OUT-01 to OUT-06, in any order, and click Run.
> - Run analyzes only that outage, fresh each time, using data/uber_replayed_outage_error_logs.csv. Don't cache or save results.
> - Show these seven fields: outage_id, city, causing_service, owning_team, on_call_contact, first_error_timestamp, error_count.
> - If the log has no rows for an outage, say so clearly. Never invent a page or use the practice log.
> - Keep my rule: the service with the earliest ERROR or FATAL is the cause. The timestamp and count must be for that service, not the loudest one.
> - The whole run must finish in under 60 seconds. Give the model call a hard total limit of 40 seconds, including any retries, then show the page without it.
> - Read the key only from OPENROUTER_API_KEY. Never print, save or commit it, or send it to the browser.

## Still open

- The free model returned HTTP 429, so this page uses the rule only. It took 1.08 seconds from clicking Run; a real model answer will probably take longer.
- The supplied log only holds OUT-01, so OUT-02 to OUT-06 show as not paged.
- No contact name was provided for Platform Reliability, the team for unmapped services.
- Tested on Python 3.15, not yet on 3.11.
