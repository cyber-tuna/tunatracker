# Usage

```bash
GOAL_MILES=<mileage goal> GOAL_MOVING=<moving time goal> SERVER_URL=<server URL> CLIENT_ID=<client ID> CLIENT_SECRET=<client secret> python3 tunatracker.py
```

On first run, open the app and authenticate with Strava once. Tokens are saved
locally (`tokens.json`) and refreshed automatically, so you won't need to
re-authenticate after a restart.

Activities are cached locally (`activities.json`). Each visit to `/stats` fetches
only activities recorded since the last sync (plus a 30-day trailing window to
pick up edits) instead of re-downloading your entire history.

Configuration:
* `CLIENT_ID`, `CLIENT_SECRET`: Found at Strava.com under settings->My API Application
* `SERVER_URL`: The URL and port to which Strava will redirect the user after authentication. Defaults to "localhost:5000"
* `GOAL_MILES`: Mileage goal for the current year
* `GOAL_MOVING`: Moving time (in hours) goal for the current year
* `ACTIVITIES_FILE`: Path to the activity cache. Defaults to "activities.json"
* `TOKENS_FILE`: Path to the OAuth token file. Defaults to "tokens.json"
* `GEAR_FILE`: Path to the gear metadata/purchase-price file. Defaults to "gear.json"
* `MAINTENANCE_FILE`: Path to the maintenance log. Defaults to "maintenance.json"
* `COMPONENTS_FILE`: Path to the component records. Defaults to "components.json"
* `DEBUG`: Optional debug flag. If set, the local activity cache is used and no Strava API calls are made (offline mode)

## Gear tracking

The `/gear` page lists every gear item (bikes and shoes) seen in your
activities, with miles, hours, activity count, total cost, and cost per
mile/hour. Click a gear item to set its purchase price, log maintenance
(date, description, cost), and track components (chain, tires, ...) with
install/removal dates — component mileage accrues from the gear's activities
while installed. Gear names are fetched from Strava once and cached in
`gear.json`; visit `/gear?resync_gear=1` to refresh them (e.g. after renaming
a bike or retiring it on Strava).

## Forcing a full resync

Visit `/stats?resync=1` to ignore the cache window and re-fetch your entire
activity history (e.g. to rebuild the cache from scratch).
