"""Build one page for one outage. The command line and the web page both use this."""

import queue
import threading
import time

from .cause import ModelError, ask_model, build_facts
from .teams import find_owner

# Total time allowed for the model, so the whole run stays under 60 seconds.
MODEL_LIMIT_SECONDS = 40


class NoErrorsFound(Exception):
    """The log has no ERROR or FATAL rows for this outage."""


def ask_with_limit(ask, facts, limit):
    """Return (answer, problem). Stop waiting after `limit` seconds in total."""
    result = queue.Queue()

    def work():
        try:
            result.put((ask(facts), None))
        except ModelError as error:
            result.put((None, str(error)))
        except Exception as error:  # The page must go out whatever goes wrong here.
            result.put((None, f"Unexpected problem: {type(error).__name__}."))

    # A network timeout only limits each wait, not the total, so use a thread.
    threading.Thread(target=work, daemon=True).start()
    try:
        return result.get(timeout=limit)
    except queue.Empty:
        return None, f"No reply within {limit} seconds."


def build_page(rows, outage_id, team_map, ask=ask_model, limit=MODEL_LIMIT_SECONDS):
    """Return the page details as a dictionary.

    The rule picks the cause. The model is a second opinion, so if it is
    slow, unavailable or disagrees, the page still goes out and says so.
    """
    started = time.perf_counter()
    try:
        facts, cause = build_facts(rows, outage_id)
    except ValueError as error:
        raise NoErrorsFound(str(error)) from None

    answer, problem = ask_with_limit(ask, facts, limit)
    if answer is None:
        model_check = f"No answer. {problem}"
    elif answer["top_suspect"] == cause:
        model_check = f"Agrees on {cause}."
    else:
        model_check = f"DISAGREES, suspects {answer['top_suspect']}. Check both."

    details = facts["services"][0]
    # The upstream service that most of the cause's errors point to, if any.
    upstream, upstream_errors = next(
        iter(details["errors_by_upstream"].items()), (None, 0)
    )
    upstream_link = "none"
    if upstream:
        upstream_link = (
            f"{cause} -> {upstream} "
            f"({upstream_errors} of {details['error_count']} errors)"
        )
    owner, is_mapped = find_owner(team_map, cause)
    return {
        "outage_id": outage_id,
        "city": next(row["city"] for row in rows if row["outage_id"] == outage_id),
        "causing_service": cause,
        "owning_team": owner["team"],
        "on_call_contact": owner["contact"],
        "first_error_timestamp": details["first_error_time"],
        "error_count": details["error_count"],
        "upstream_link": upstream_link,
        "top_error_code": details["top_error_code"],
        "model_check": model_check,
        "unmapped": not is_mapped,
        "seconds": time.perf_counter() - started,
    }


def format_page(page):
    """Return the page as text."""
    lines = [f"===== OUTAGE PAGE: {page['outage_id']} ====="]
    if page["unmapped"]:
        lines.append(f"UNMAPPED SERVICE: {page['causing_service']} is not in the team map.")
    lines += [
        f"{name + ':':<23}{value}"
        for name, value in page.items()
        if name not in ("unmapped", "seconds")
    ]
    lines.append(f"{'seconds:':<23}{page['seconds']:.2f}")
    return "\n".join(lines)
