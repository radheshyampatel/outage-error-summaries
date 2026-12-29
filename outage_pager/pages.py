"""Build one page for one outage. Nothing here prints, so a web page can use it."""

import time

from .cause import ModelError, ask_model, build_facts
from .teams import find_team


class NoErrorsFound(Exception):
    """The log has no ERROR or FATAL rows for this outage."""


def build_page(rows, outage_id, team_map, ask=ask_model):
    """Return the page details as a dictionary.

    The rule picks the cause. The model is a second opinion, so if it is
    unavailable or disagrees, the page still goes out and says so.
    """
    started = time.perf_counter()
    try:
        facts, cause = build_facts(rows, outage_id)
    except ValueError as error:
        raise NoErrorsFound(str(error)) from None

    model_suspect = None
    try:
        model_suspect = ask(facts)["top_suspect"]
        if model_suspect == cause:
            model_check = f"agrees on {cause}"
        else:
            model_check = f"DISAGREES, suspects {model_suspect}. Check both."
    except ModelError as error:
        model_check = f"no answer. {error}"

    details = facts["services"][0]
    # The upstream service that most of the cause's errors point to, if any.
    upstream, upstream_errors = next(
        iter(details["errors_by_upstream"].items()), (None, 0)
    )
    return {
        "outage_id": outage_id,
        "team": find_team(team_map, cause),
        "cause_service": cause,
        "first_error_time": details["first_error_time"],
        "error_count": details["error_count"],
        "upstream_service": upstream,
        "upstream_error_count": upstream_errors,
        "top_error_code": details["top_error_code"],
        "model_suspect": model_suspect,
        "model_check": model_check,
        "seconds": time.perf_counter() - started,
    }


def format_page(page):
    """Return the page as text."""
    upstream = "none"
    if page["upstream_service"]:
        upstream = (
            f"{page['cause_service']} -> {page['upstream_service']} "
            f"({page['upstream_error_count']} of {page['error_count']} errors)"
        )
    fields = [
        ("Page to", page["team"]),
        ("Cause service", f"{page['cause_service']} (most likely, not confirmed)"),
        ("Earliest error", page["first_error_time"]),
        ("Upstream link", upstream),
        ("Top error code", page["top_error_code"]),
        ("Model check", page["model_check"]),
        ("Time to page", f"{page['seconds']:.2f} seconds"),
    ]
    lines = [f"===== OUTAGE PAGE: {page['outage_id']} ====="]
    lines += [f"{name + ':':<16}{value}" for name, value in fields]
    return "\n".join(lines)
