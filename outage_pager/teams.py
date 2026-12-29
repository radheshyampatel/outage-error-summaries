"""Look up which on-call team owns a service."""

import json

FALLBACK = "fallback"


def load_team_map(path):
    """Return the team map. It must have a fallback team."""
    with open(path, encoding="utf-8") as file:
        team_map = json.load(file)
    if not team_map.get(FALLBACK):
        raise ValueError(f"{path} needs a '{FALLBACK}' team.")
    return team_map


def find_team(team_map, service):
    """Return the owning team, or the fallback team for an unknown service."""
    return team_map.get(service) or team_map[FALLBACK]
