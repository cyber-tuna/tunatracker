#!/usr/bin/python3

import base64
import datetime
import os
import sys
from io import BytesIO

import matplotlib
matplotlib.use("Agg")  # headless: render plots without a display server
import matplotlib.pyplot as plt

from flask import Flask, redirect, render_template, request, url_for

import storage
import strava
from stats import Activity, Goal, Stats

app = Flask(__name__)


def generate_colors(num_colors):
    # Generate a list of colors using matplotlib's default color cycle
    return plt.cm.tab10.colors[:num_colors]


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
    activity_type_count = {}
    activity_distance_by_type = {}
    stats_by_year = {}

    # ?resync=1 forces a full re-fetch, rebuilding the local cache from scratch.
    full = request.args.get('resync') is not None
    activities = strava.sync(full=full)

    stats = Stats()
    plot_miles = {}
    plot_mt = {}

    for activity in activities:
        # tally up activity totals by type
        activity_type = activity["sport_type"]
        activity_type_count.setdefault(activity_type, 0)
        activity_type_count[activity_type] += 1

        # tally up activity distance by type
        activity_distance_by_type.setdefault(activity_type, 0)
        activity_distance_by_type[activity_type] += activity["distance"]

        # tally up yearly mileage and moving time
        year = datetime.datetime.strptime(activity["start_date"], "%Y-%m-%dT%H:%M:%SZ").year
        month = datetime.datetime.strptime(activity["start_date"], "%Y-%m-%dT%H:%M:%SZ").month
        stats_by_year.setdefault(year, [0,0]) # [distance, moving_time]
        stats_by_year[year][0] += activity["distance"]
        stats_by_year[year][1] += activity["moving_time"]

        activity_type = activity["sport_type"]

        # A hack for now to lump any activity using bike "Kinetic X or Kinetic GMC" into virtual rides.
        # Manually ascertained the gear ID
        if activity["gear_id"] in ["b11855420", "b8536861"] or \
           activity["trainer"]:
            activity_type = "VirtualRide"

        plot_miles.setdefault(year, [0] * 12)[month-1] += activity["distance"]
        plot_mt.setdefault(year, [0] * 12)[month-1] += activity["moving_time"]

        stats.add_activity(Activity(activity_type, year, activity["distance"], activity["moving_time"]))


    # plot mileage
    fig = plt.figure(figsize=(15, 6))

    num_years = len(plot_miles)
    colors = generate_colors(num_years)

    for i, (year, data) in enumerate(plot_miles.items()):
        int_data = [int(x * 0.000621371) for x in data]
        plt.plot(range(1, 13), int_data, label=str(year), color=colors[i])

    plt.xlabel('Month')
    plt.ylabel('Miles Moved')
    plt.title('Monthly Miles Moved by Year')
    plt.xticks(range(1, 13), ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])

    maximum = max([int(max(data) * 0.000621371) for data in plot_miles.values()])
    plt.yticks(range(0, maximum + 1, 10))  # Adjust y-axis ticks
    plt.grid(color='lightgray', linestyle='-', linewidth=0.5)
    plt.legend()

    # Convert plot to base64 encoded image
    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    plot_data = base64.b64encode(buffer.getvalue()).decode()
    buffer.close()
    plt.close(fig)


    # plot moving time
    fig = plt.figure(figsize=(15, 6))

    num_years = len(plot_mt)
    colors = generate_colors(num_years)

    for i, (year, data) in enumerate(plot_mt.items()):
        int_data = [int(x / 3600) for x in data]
        plt.plot(range(1, 13), int_data, label=str(year), color=colors[i])

    plt.xlabel('Month')
    plt.ylabel('Moving Time')
    plt.title('Monthly Moving Time by Year')
    plt.xticks(range(1, 13), ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])

    maximum = max([int(max(data) / 3600) for data in plot_mt.values()])
    plt.yticks(range(0, maximum + 1, 2))  # Adjust y-axis ticks
    plt.grid(color='lightgray', linestyle='-', linewidth=0.5)
    plt.legend()

    # Convert plot to base64 encoded image
    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    plot_data2 = base64.b64encode(buffer.getvalue()).decode()
    buffer.close()
    plt.close(fig)


    # Convert to miles
    for key in activity_distance_by_type:
        activity_distance_by_type[key] = str(int(float(activity_distance_by_type[key]) * 0.000621371))

    # Convert to miles and seconds
    for key in stats_by_year:
        stats_by_year[key][0] = str(int(float(stats_by_year[key][0]) * 0.000621371))
        stats_by_year[key][1] = str(int(float(stats_by_year[key][1]) / 3600))

    year = datetime.datetime.now().year
    goal_miles = int(os.environ.get("GOAL_MILES", 100))
    goal_moving = int(os.environ.get("GOAL_MOVING", 100))
    goal = Goal(goal_miles, goal_moving, stats.get_total_distance_by_year(year), stats.get_total_moving_time_by_year(year))

    return render_template('stats.html', stats=stats, goal=goal, mile_plot=plot_data, moving_time_plot=plot_data2)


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
