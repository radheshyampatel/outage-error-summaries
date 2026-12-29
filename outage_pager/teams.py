"""Look up which on-call team owns a service."""

import json

FALLBACK = "fallback"


def load_team_map(path):
    """Return the team map. Every entry needs a team and a contact."""
    with open(path, encoding="utf-8") as file:
        team_map = json.load(file)
    if FALLBACK not in team_map:
        raise ValueError(f"{path} needs a '{FALLBACK}' entry.")
    for service, owner in team_map.items():
        if not owner.get("team") or not owner.get("contact"):
            raise ValueError(f"{path}: '{service}' needs a team and a contact.")
    return team_map


def find_owner(team_map, service):
    """Return (owner, is_mapped). Unknown services get the fallback owner."""
    is_mapped = service in team_map and service != FALLBACK
    return team_map[service if is_mapped else FALLBACK], is_mapped
