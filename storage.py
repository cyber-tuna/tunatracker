"""Local persistence: JSON caches for activities, tokens, and gear data.

Activities come back from the Strava API as JSON dicts, so we store them
verbatim as a list -- no schema or serialization layer needed. The whole file
is rewritten on each change, which is negligible at personal-activity volumes.
Gear metadata, maintenance log entries, and component records follow the same
pattern in their own files.
"""

import datetime
import json
import os

ACTIVITIES_FILE = os.environ.get("ACTIVITIES_FILE", "activities.json")
TOKENS_FILE = os.environ.get("TOKENS_FILE", "tokens.json")
GEAR_FILE = os.environ.get("GEAR_FILE", "gear.json")
MAINTENANCE_FILE = os.environ.get("MAINTENANCE_FILE", "maintenance.json")
COMPONENTS_FILE = os.environ.get("COMPONENTS_FILE", "components.json")


def _load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r") as f:
        return json.load(f)


def _save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f)


def load_activities():
    """Return the cached activity list, or [] if there is no cache yet."""
    return _load_json(ACTIVITIES_FILE, [])


def save_activities(activities):
    """Write the full activity list to the cache file."""
    _save_json(ACTIVITIES_FILE, activities)


def latest_start_epoch(activities):
    """Newest activity start_date as a unix epoch, or None if the list is empty.

    Used to build the Strava `after` parameter for incremental fetches.
    """
    if not activities:
        return None
    newest = max(
        datetime.datetime.strptime(a["start_date"], "%Y-%m-%dT%H:%M:%SZ")
        for a in activities
    )
    return int(newest.replace(tzinfo=datetime.timezone.utc).timestamp())


def merge_activities(existing, fetched):
    """Merge two activity lists, deduped by activity id.

    Fetched activities win over existing ones, so edits to recently-synced
    activities are picked up. Order is preserved by start_date (ascending).
    """
    by_id = {a["id"]: a for a in existing}
    for a in fetched:
        by_id[a["id"]] = a
    return sorted(by_id.values(), key=lambda a: a["start_date"])


def load_tokens():
    """Return the saved OAuth tokens dict, or None if not authenticated yet."""
    return _load_json(TOKENS_FILE, None)


def save_tokens(tokens):
    """Persist the OAuth tokens dict to disk."""
    _save_json(TOKENS_FILE, tokens)


def load_gear():
    """Return the gear dict keyed by gear_id, or {} if no cache yet.

    Each entry holds Strava metadata under "meta" plus user-owned fields
    (e.g. "purchase_price"), kept separate so a metadata re-fetch never
    clobbers user data.
    """
    return _load_json(GEAR_FILE, {})


def save_gear(gear):
    """Persist the gear dict to disk."""
    _save_json(GEAR_FILE, gear)


def load_maintenance():
    """Return the maintenance log entry list, or [] if no file yet."""
    return _load_json(MAINTENANCE_FILE, [])


def save_maintenance(entries):
    """Persist the maintenance log entry list to disk."""
    _save_json(MAINTENANCE_FILE, entries)


def load_components():
    """Return the component record list, or [] if no file yet."""
    return _load_json(COMPONENTS_FILE, [])


def save_components(components):
    """Persist the component record list to disk."""
    _save_json(COMPONENTS_FILE, components)
