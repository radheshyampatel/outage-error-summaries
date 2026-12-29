"""Find the service that most likely caused an outage.

Python works out the facts and a rule-based suspect. A model then weighs the
same facts without being told the rule-based suspect.
"""

import argparse
import json
import os
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

from summarize import COUNTED_SEVERITIES, read_logs, summarize

MODEL = "z-ai/glm-5.3:free"
API_URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_NAME = "OPENROUTER_API_KEY"
ENV_FILE = Path(__file__).resolve().parent / ".env"

INSTRUCTIONS = """You help an on-call engineer find the service that most likely caused an outage.
Use only the facts provided. The counts are already correct, so do not recount them.
Failing first is a clue, not proof. The service with the most errors may only be a victim.
errors_by_upstream shows which service was being called when an error happened.
errors_without_upstream are errors that name no other service.
early_warnings are not failures and are not in the error counts.
second_suspect may be null. Keep each text short and in plain language."""


class ModelError(Exception):
    """The model could not give a usable answer."""


def build_facts(rows, outage_id):
    """Return (facts, rule_suspect) for one outage."""
    rows = [row for row in rows if row["outage_id"] == outage_id]
    summaries = summarize(rows)
    if not summaries:
        raise ValueError(f"No ERROR or FATAL rows found for {outage_id}.")

    services = []
    for summary in summaries:
        upstreams = Counter(
            row["upstream_service"]
            for row in rows
            if row["service"] == summary["service"]
            and row["severity"] in COUNTED_SEVERITIES
        )
        without_upstream = upstreams.pop("", 0)
        services.append(
            {
                "service": summary["service"],
                "first_error_time": summary["first_error_time"],
                "error_count": summary["error_count"],
                "errors_by_upstream": dict(upstreams.most_common()),
                "errors_without_upstream": without_upstream,
            }
        )

    # summarize() puts the earliest failure first.
    suspect = services[0]
    facts = {
        "outage_id": outage_id,
        "services": services,
        "early_warnings": early_warnings(rows, suspect),
    }
    return facts, suspect["service"]


def early_warnings(rows, suspect):
    """Summarize earlier WARN rows from services the suspect's errors point to."""
    result = []
    for service in suspect["errors_by_upstream"]:
        warnings = [
            row
            for row in rows
            if row["service"] == service
            and row["severity"] == "WARN"
            and row["timestamp"] < suspect["first_error_time"]
        ]
        if warnings:
            times = [row["timestamp"] for row in warnings]
            result.append(
                {
                    "service": service,
                    "warning_count": len(warnings),
                    "first_time": min(times),
                    "last_time": max(times),
                    "highest_latency_ms": max(int(row["latency_ms"]) for row in warnings),
                }
            )
    return result


def load_key():
    """Return the API key from the environment or .env, or None."""
    key = os.environ.get(KEY_NAME, "").strip()
    if not key and ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == KEY_NAME:
                key = value.strip().strip("\"'")
    return key or None


def build_request(facts):
    """Return the request body. It never mentions the rule-based suspect."""
    # Alphabetical order, so the list order gives no hint.
    services = sorted(facts["services"], key=lambda s: s["service"])
    names = [s["service"] for s in services]
    text_list = {"type": "array", "items": {"type": "string"}}
    fields = {
        "top_suspect": {"type": "string", "enum": names},
        "evidence": text_list,
        "second_suspect": {"type": ["string", "null"], "enum": names + [None]},
        "doubts": text_list,
        "next_check": {"type": "string"},
    }
    return {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": json.dumps({**facts, "services": services})},
        ],
        "temperature": 0,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "cause",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": fields,
                    "required": list(fields),
                    "additionalProperties": False,
                },
            },
        },
        "provider": {"require_parameters": True},
    }


def send_request(body, key):
    """Send the request to OpenRouter and return the decoded reply."""
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        reasons = {
            401: "OpenRouter did not accept the API key.",
            429: "The free model is busy or a request limit was reached. Try again later.",
        }
        reason = reasons.get(error.code, "The model is unavailable.")
        raise ModelError(f"{reason} (HTTP {error.code})") from None
    except (OSError, ValueError) as error:
        raise ModelError(f"Could not get a reply from OpenRouter: {error}") from None


def parse_reply(reply, services):
    """Return the model's answer, or raise ModelError if it is not usable."""
    try:
        answer = json.loads(reply["choices"][0]["message"]["content"])
        top, second = answer["top_suspect"], answer["second_suspect"]
        lists_ok = all(
            isinstance(answer[name], list)
            and all(isinstance(item, str) for item in answer[name])
            for name in ("evidence", "doubts")
        )
        fields_ok = lists_ok and isinstance(answer["next_check"], str)
    except (KeyError, IndexError, TypeError, ValueError):
        raise ModelError("The model's reply was not in the expected format.") from None
    if not fields_ok:
        raise ModelError("The model's reply was not in the expected format.")
    if top not in services or (second is not None and second not in services):
        raise ModelError("The model named a service that is not in the log.")
    return answer


def ask_model(facts, send=send_request):
    """Return the model's checked answer."""
    key = load_key()
    if not key:
        raise ModelError(f"{KEY_NAME} is missing. Add it to .env.")
    reply = send(build_request(facts), key)
    return parse_reply(reply, [s["service"] for s in facts["services"]])


def format_report(facts, rule_suspect, answer=None, problem=None):
    """Return the report as text."""
    lines = [f"Outage {facts['outage_id']}", "", "FACTS (ERROR and FATAL only)"]
    for s in facts["services"]:
        points_to = [f"{name} {count}" for name, count in s["errors_by_upstream"].items()]
        points_to.append(f"no upstream {s['errors_without_upstream']}")
        lines.append(
            f"- {s['service']}: first error {s['first_error_time']}, "
            f"{s['error_count']} errors ({', '.join(points_to)})"
        )

    lines += ["", "EARLY WARNINGS (not counted as errors)"]
    for w in facts["early_warnings"]:
        lines.append(
            f"- {w['service']}: {w['warning_count']} warnings, {w['first_time']} to "
            f"{w['last_time']}, highest latency {w['highest_latency_ms']} ms"
        )
    if not facts["early_warnings"]:
        lines.append("- none")

    lines += ["", f"RULE: most likely cause is {rule_suspect} (earliest ERROR or FATAL)"]
    if answer is None:
        lines += ["", f"MODEL: no answer. {problem}"]
        return "\n".join(lines)

    lines += ["", f"MODEL ({MODEL}): most likely cause is {answer['top_suspect']}"]
    lines += [f"- evidence: {item}" for item in answer["evidence"]]
    lines.append(f"- second suspect: {answer['second_suspect'] or 'none'}")
    lines += [f"- doubt: {item}" for item in answer["doubts"]]
    lines += [f"- next check: {answer['next_check']}", ""]
    if answer["top_suspect"] == rule_suspect:
        lines.append(f"RESULT: the rule and the model AGREE on {rule_suspect}.")
    else:
        lines.append(
            f"RESULT: DISAGREEMENT. The rule says {rule_suspect}, the model says "
            f"{answer['top_suspect']}. A person should check both."
        )
    lines.append("This is the most likely cause, not a confirmed one.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", help="path to the outage error log CSV")
    parser.add_argument("outage_id", help="outage to analyze, such as OUT-01")
    args = parser.parse_args()

    try:
        facts, rule_suspect = build_facts(read_logs(args.logs), args.outage_id)
    except ValueError as error:
        parser.exit(1, f"{error}\n")

    answer = problem = None
    try:
        answer = ask_model(facts)
    except ModelError as error:
        problem = str(error)
    print(format_report(facts, rule_suspect, answer, problem))


if __name__ == "__main__":
    main()
