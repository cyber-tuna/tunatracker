"""Strava API client: OAuth token handling and incremental activity fetching."""

import os
import time

import requests

import storage

client_id = os.environ.get("CLIENT_ID", None)
client_secret = os.environ.get("CLIENT_SECRET", None)

# Re-fetch a trailing window of already-cached activities so edits made on
# Strava after an activity was first synced get picked up. 30 days.
RESYNC_MARGIN_SECONDS = 30 * 24 * 3600

TOKEN_URL = "https://www.strava.com/oauth/token"
ACTIVITIES_URL = "https://www.strava.com/api/v3/athlete/activities"
GEAR_URL = "https://www.strava.com/api/v3/gear/{}"


def exchange_code(code):
    """Exchange an OAuth authorization code for a token set (includes athlete id)."""
    params = {'client_id': client_id,
              'client_secret': client_secret,
              'code': code,
              'grant_type': 'authorization_code'}
    res = requests.post(TOKEN_URL, params=params)
    data = res.json()
    return {
        'access_token': data['access_token'],
        'refresh_token': data['refresh_token'],
        'expires_at': data['expires_at'],
        'id': data['athlete']['id'],
    }


def refresh_tokens(refresh_token):
    """Exchange a refresh token for a fresh access token."""
    params = {'client_id': client_id,
              'client_secret': client_secret,
              'grant_type': 'refresh_token',
              'refresh_token': refresh_token}
    res = requests.post(TOKEN_URL, params=params)
    data = res.json()
    return {
        'access_token': data['access_token'],
        'refresh_token': data['refresh_token'],
        'expires_at': data['expires_at'],
    }


def valid_access_token():
    """Return a non-expired access token, refreshing and persisting if needed.

    Returns None if there are no saved tokens (i.e. not authenticated yet).
    """
    tokens = storage.load_tokens()
    if not tokens:
        return None

    if tokens['expires_at'] <= int(time.time()):
        refreshed = refresh_tokens(tokens['refresh_token'])
        tokens.update(refreshed)
        storage.save_tokens(tokens)

    return tokens['access_token']


def fetch_activities(access_token, after=None):
    """Fetch activities from Strava, paginating until exhausted.

    If `after` (a unix epoch) is given, only activities recorded after that
    time are returned.
    """
    headers = {'accept': 'application/json',
               'authorization': f'Bearer {access_token}'}
    activities = []
    page = 1
    while True:
        params = {'per_page': '100', 'page': str(page)}
        if after is not None:
            params['after'] = str(after)
        res = requests.get(ACTIVITIES_URL, params=params, headers=headers)
        batch = res.json()
        if len(batch) == 0:
            break
        activities.extend(batch)
        page += 1
    return activities


def sync(full=False):
    """Return the full activity list, fetching only what's new since last sync.

    With DEBUG set, skips the network entirely and serves the local cache.
    With full=True, ignores the cache window and re-fetches everything.
    """
    cached = storage.load_activities()

    if os.environ.get("DEBUG", None):
        return cached

    access_token = valid_access_token()

    after = None
    if not full:
        latest = storage.latest_start_epoch(cached)
        if latest is not None:
            after = latest - RESYNC_MARGIN_SECONDS

    fetched = fetch_activities(access_token, after=after)
    merged = storage.merge_activities(cached, fetched)
    storage.save_activities(merged)
    return merged


def fetch_gear(access_token, gear_id):
    """Fetch one gear item's metadata, or None on failure (e.g. deleted gear)."""
    headers = {'accept': 'application/json',
               'authorization': f'Bearer {access_token}'}
    res = requests.get(GEAR_URL.format(gear_id), headers=headers)
    if res.status_code != 200:
        return None
    return res.json()


def sync_gear(activities, full=False):
    """Return the gear dict, fetching metadata for gear ids not yet cached.

    Gear ids come from the activity cache. With DEBUG set, serves the local
    cache without network calls. With full=True, re-fetches metadata for every
    id (picks up renames, retired flags, updated odometers). A failed fetch
    stores a stub so rendering works and the id isn't retried on every load.
    """
    cached = storage.load_gear()

    if os.environ.get("DEBUG", None):
        return cached

    needed = {a["gear_id"] for a in activities if a.get("gear_id")}
    if not full:
        needed = {gid for gid in needed if "meta" not in cached.get(gid, {})}
    if not needed:
        return cached

    access_token = valid_access_token()
    for gear_id in needed:
        meta = fetch_gear(access_token, gear_id)
        if meta is None:
            meta = {"id": gear_id, "name": gear_id}
        cached.setdefault(gear_id, {})["meta"] = meta

    storage.save_gear(cached)
    return cached
