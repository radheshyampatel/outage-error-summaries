# Outage pager: short note

**Result:** OUT-01 pages **Routing and ETA On-Call** for `eta-routing`, in 1.00 seconds. Time varies a little between runs; an earlier run took 1.10 seconds.

**The model did not answer.** The free model, `z-ai/glm-5.3:free`, returned HTTP 429, so the page uses the rule (earliest `ERROR` or `FATAL`) and says so. The time includes that failed call. A real answer will probably take longer.

**OUT-02 to OUT-06 are NOT PAGED.** The log file has 179 rows, all for OUT-01, so there is nothing to page on. The supplied export only holds OUT-01: a fresh download was identical, and no fuller export is available. The pager is ready to run all six once the data exists. The exit code is 1 because five outages had no page. Tests with made-up rows show that the pager prints one page for each of the six outages when there is data.

Full output: [pager-terminal-output.txt](pager-terminal-output.txt)

**Six-page practice run:** [pager-six-outages-output.txt](pager-six-outages-output.txt) shows a timed page for each of the six outages, but OUT-02 to OUT-06 in it are made-up practice data (`data/practice_six_outages.csv`), not real outages. In all six, the pager chose the first service to fail, not the loudest one. OUT-06 uses a service that isn't in the team map, so it goes to the fallback team. The model returned HTTP 429 each time, so these pages use the rule only.

## Key prompt

This is the prompt given to Claude Code:

> Build the outage pager script. For each outage OUT-01 to OUT-06, it should load the logs, build the per-service error summary, run my cause finder (OpenRouter call plus my cause rule), look up the owning team in team_map.json (use fallback if the service is missing), and print exactly one page with the cause service, earliest error time, upstream link, top error code and the owning team. Put the routing code in one Python package so a web page can import it later. Time each outage from loaded logs to printed page and print the seconds on the page. Read the OpenRouter key and model id from environment variables only.

What mattered most in it:

- **"Exactly one page"** stops one outage from paging several teams.
- **"Use fallback if the service is missing"** means a page always has an owner.
- **"Environment variables only"** keeps the key out of the code and the repo.

The prompt did not say what to do when the model fails or an outage has no logs. The pager still sends the page using the rule, and reports missing outages instead of inventing pages.
