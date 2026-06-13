#!/usr/bin/python3

import datetime
import json
import os
import sys

from flask import Flask, redirect, render_template, request, url_for

import storage
import strava
from stats import Activity, Goal, Stats

app = Flask(__name__)

# Gear IDs for indoor trainers ("Kinetic X", "Kinetic GMC"), manually looked up.
# Activities on this gear (or flagged as a trainer) are lumped into VirtualRide.
VIRTUAL_RIDE_GEAR_IDS = {"b11855420", "b8536861"}

# Shorter labels for the activity column. Strava's sport_type names are verbose
# and waste horizontal space in the tables; map them to compact display names.
DISPLAY_NAMES = {"MountainBikeRide": "MTB", "TrailRun":"Trail Run", "Kayaking": "Kayak", "VirtualRide": "Trainer"}


@app.route("/authenticate")
def authenticate():
    server_url = os.environ.get("SERVER_URL", "localhost:5000")
    return redirect(f'http://www.strava.com/oauth/authorize?client_id={strava.client_id}&response_type=code&redirect_uri=http://{server_url}/exchange_token&approval_prompt=force&scope=activity:read_all')


@app.route("/exchange_token")
def exchange_token():
    code = request.args.get('code')
    tokens = strava.exchange_code(code)
    storage.save_tokens(tokens)
    return redirect(url_for('stats'))


@app.route("/stats")
def stats():
    # ?resync=1 forces a full re-fetch, rebuilding the local cache from scratch.
    full = request.args.get('resync') is not None
    activities = strava.sync(full=full)

    stats = Stats()
    plot_miles = {}
    plot_mt = {}
    commute_miles = {}

    for activity in activities:
        start = datetime.datetime.strptime(activity["start_date"], "%Y-%m-%dT%H:%M:%SZ")
        year, month = start.year, start.month

        activity_type = activity["sport_type"]
        if activity["gear_id"] in VIRTUAL_RIDE_GEAR_IDS or activity["trainer"]:
            activity_type = "VirtualRide"
        # Apply after reclassification so the gear/trainer override works on the
        # raw sport_type before it gets shortened.
        activity_type = DISPLAY_NAMES.get(activity_type, activity_type)

        if activity.get("commute"):
            commute_miles[year] = commute_miles.get(year, 0) + activity["distance"]

        plot_miles.setdefault(year, [0] * 12)[month-1] += activity["distance"]
        plot_mt.setdefault(year, [0] * 12)[month-1] += activity["moving_time"]

        stats.add_activity(Activity(activity_type, year, activity["distance"], activity["moving_time"]))

    # Convert raw meter/second tallies to miles/hours for the charts.
    miles_chart = {
        str(year): [int(m * 0.000621371) for m in monthly]
        for year, monthly in sorted(plot_miles.items())
    }
    mt_chart = {
        str(year): [int(s / 3600) for s in monthly]
        for year, monthly in sorted(plot_mt.items())
    }

    year = datetime.datetime.now().year
    goal_miles = int(os.environ.get("GOAL_MILES", 100))
    goal_moving = int(os.environ.get("GOAL_MOVING", 100))
    goal = Goal(goal_miles, goal_moving, stats.get_total_distance_by_year(year), stats.get_total_moving_time_by_year(year))

    # Descending year order to match the stats tables (current year first).
    commute_miles_display = {y: int(m * 0.000621371) for y, m in sorted(commute_miles.items(), reverse=True)}

    return render_template(
        'stats.html',
        stats=stats,
        goal=goal,
        miles_chart=json.dumps(miles_chart),
        mt_chart=json.dumps(mt_chart),
        commute_miles=commute_miles_display,
    )


@app.route("/")
def index():
    if storage.load_tokens():
        return redirect(url_for('stats'))
    return render_template('index.html', image_url='/static/btn_strava_connectwith_light.png', link_url="authenticate")


# main driver function
if __name__ == '__main__':
    if not strava.client_id:
        print("ERROR: CLIENT_ID not set")
        sys.exit()
    if not strava.client_secret:
        print("ERROR: CLIENT_SECRET not set")
        sys.exit()

    app.run(host='0.0.0.0', debug=True)
