"""Local persistence: a JSON activity cache and a JSON token file.

Activities come back from the Strava API as JSON dicts, so we store them
verbatim as a list -- no schema or serialization layer needed. The whole file
is rewritten on each sync, which is negligible at personal-activity volumes.
"""

import datetime
import json
import os

ACTIVITIES_FILE = os.environ.get("ACTIVITIES_FILE", "activities.json")
TOKENS_FILE = os.environ.get("TOKENS_FILE", "tokens.json")


def load_activities():
    """Return the cached activity list, or [] if there is no cache yet."""
    if not os.path.exists(ACTIVITIES_FILE):
        return []
    with open(ACTIVITIES_FILE, "r") as f:
        return json.load(f)


def save_activities(activities):
    """Write the full activity list to the cache file."""
    with open(ACTIVITIES_FILE, "w") as f:
        json.dump(activities, f)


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
    if not os.path.exists(TOKENS_FILE):
        return None
    with open(TOKENS_FILE, "r") as f:
        return json.load(f)


def save_tokens(tokens):
    """Persist the OAuth tokens dict to disk."""
    with open(TOKENS_FILE, "w") as f:
        json.dump(tokens, f)
