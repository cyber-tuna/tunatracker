import datetime


def _miles(meters):
    return int(meters * 0.000621371)


def _hours(seconds):
    return int(seconds / 3600)


class Activity:
    def __init__(self, activity_type, year, distance, moving_time):
        self.activity_type = activity_type
        self.year = year
        self.distance = distance
        self.moving_time = moving_time


class Goal:
    def __init__(self, target_miles, target_moving_time, total_miles, total_moving_time):
        self.target_miles = target_miles
        self.target_moving_time = target_moving_time

        # Get the current date
        current_date = datetime.date.today()

        # Get the last day of the current year
        last_day_of_year = datetime.date(current_date.year, 12, 31)

        # Calculate the number of days remaining in the year
        remaining_days = (last_day_of_year - current_date).days

        # Calculate the number of weeks remaining
        weeks_remaining = remaining_days / 7

        remaining_miles = max(0, self.target_miles - total_miles)
        remaining_moving_time = max(0, self.target_moving_time - total_moving_time)

        self.miles_per_day = round(remaining_miles/remaining_days, 2)
        self.miles_per_week = round(remaining_miles/weeks_remaining, 2)

        self.moving_per_day = round(60*(remaining_moving_time/remaining_days), 2) # minutes
        self.moving_per_week = round(remaining_moving_time/weeks_remaining, 2)

        self.miles_percent_complete = round((total_miles/target_miles)*100, 1)
        self.moving_time_percent_complete = round((total_moving_time/target_moving_time)*100, 1)


class Stats:
    """Aggregates activity totals from a single source of truth.

    All tallies live in one nested dict, ``year -> type -> bucket``, where each
    bucket holds raw ``distance`` (meters), ``moving_time`` (seconds), and
    ``count``. Per-year and per-type totals are summed on demand, so there is
    no parallel bookkeeping to keep in sync.
    """

    def __init__(self):
        self._tally = {}

    def add_activity(self, activity):
        bucket = self._tally.setdefault(activity.year, {}).setdefault(
            activity.activity_type, {"distance": 0, "moving_time": 0, "count": 0})
        bucket["distance"] += activity.distance
        bucket["moving_time"] += activity.moving_time
        bucket["count"] += 1

    def get_years(self):
        # Descending so the current year is the leftmost column (no horizontal
        # scroll needed to see it on mobile).
        return sorted(self._tally, reverse=True)

    def get_activity_types(self):
        types = set()
        for by_type in self._tally.values():
            types.update(by_type)
        return sorted(types)

    def _sum(self, field, year=None, act_type=None):
        """Sum a bucket field, optionally restricted to a year and/or type."""
        years = [year] if year is not None else self._tally
        total = 0
        for y in years:
            for t, bucket in self._tally.get(y, {}).items():
                if act_type is None or t == act_type:
                    total += bucket[field]
        return total

    _miles = staticmethod(_miles)
    _hours = staticmethod(_hours)

    def get_total_distance_by_type(self, act_type):
        return self._miles(self._sum("distance", act_type=act_type))

    def get_total_distance_by_year(self, year):
        return self._miles(self._sum("distance", year=year))

    def get_distance_by_year_type(self, year, act_type):
        return self._miles(self._sum("distance", year=year, act_type=act_type))

    def get_total_moving_time_by_type(self, act_type):
        return self._hours(self._sum("moving_time", act_type=act_type))

    def get_total_moving_time_by_year(self, year):
        return self._hours(self._sum("moving_time", year=year))

    def get_moving_time_by_year_type(self, year, act_type):
        return self._hours(self._sum("moving_time", year=year, act_type=act_type))

    def get_count_by_type(self, act_type):
        return self._sum("count", act_type=act_type)

    def get_count_by_year(self, year):
        return self._sum("count", year=year)

    def get_count_by_year_type(self, year, act_type):
        return self._sum("count", year=year, act_type=act_type)


# Sentinel "removed" date for components still installed; any real date
# compares earlier, so a plain string comparison covers the open-ended range.
_FAR_FUTURE = "9999-12-31"


def _local_date(activity):
    """Activity date as YYYY-MM-DD in the athlete's local time.

    Local (not UTC) so a late-evening ride counts on the day the user
    perceives. Dates stay as strings everywhere: ISO dates compare
    lexicographically, so no parsing is needed.
    """
    return activity["start_date_local"][:10]


def _cost_per(cost, denominator):
    """Cost per mile/hour, or None when nothing has accrued yet."""
    if not denominator:
        return None
    return round(cost / denominator, 2)


def gear_totals(activities):
    """Tally distance/moving_time/count per gear_id from cached activities.

    Activities without a gear_id (kayaking etc.) contribute to no gear.
    """
    totals = {}
    for a in activities:
        gear_id = a.get("gear_id")
        if not gear_id:
            continue
        bucket = totals.setdefault(gear_id, {"distance": 0, "moving_time": 0, "count": 0})
        bucket["distance"] += a["distance"]
        bucket["moving_time"] += a["moving_time"]
        bucket["count"] += 1
    return totals


def component_totals(activities, component):
    """Distance/time/count accrued by a component while installed.

    Sums the parent gear's activities whose local date falls inside the
    component's [installed, removed] window, both ends inclusive.
    """
    start = component["installed"]
    end = component.get("removed") or _FAR_FUTURE
    totals = {"distance": 0, "moving_time": 0, "count": 0}
    for a in activities:
        if a.get("gear_id") != component["gear_id"]:
            continue
        if start <= _local_date(a) <= end:
            totals["distance"] += a["distance"]
            totals["moving_time"] += a["moving_time"]
            totals["count"] += 1
    return totals


def usage_since(activities, gear_id, date):
    """Distance/time accrued on a gear item strictly after a given date."""
    totals = {"distance": 0, "moving_time": 0}
    for a in activities:
        if a.get("gear_id") == gear_id and _local_date(a) > date:
            totals["distance"] += a["distance"]
            totals["moving_time"] += a["moving_time"]
    return totals


def miles_since_service(activities, gear_id, maintenance):
    """Miles on a gear item strictly after its most recent service date.

    Returns None if the gear has no maintenance log entries yet.
    """
    dates = [m["date"] for m in maintenance if m["gear_id"] == gear_id]
    if not dates:
        return None
    return _miles(usage_since(activities, gear_id, max(dates))["distance"])


class GearReport:
    """View model for one gear item: usage totals, logs, and cost rates."""

    def __init__(self, gear_id, entry, totals, activities, maintenance, components):
        meta = entry.get("meta", {})
        self.gear_id = gear_id
        self.name = meta.get("name") or gear_id
        self.brand_model = " ".join(
            p for p in (meta.get("brand_name"), meta.get("model_name")) if p)
        self.retired = bool(meta.get("retired"))
        # Strava gear ids are prefixed by type: "b" for bikes, "g" for shoes.
        self.is_bike = gear_id.startswith("b")
        self.strava_miles = _miles(meta.get("distance") or 0)

        self.miles = _miles(totals["distance"])
        self.hours = _hours(totals["moving_time"])
        self.count = totals["count"]

        self.purchase_price = entry.get("purchase_price")
        self.maintenance = sorted(
            (dict(m) for m in maintenance if m["gear_id"] == gear_id),
            key=lambda m: m["date"], reverse=True)
        for m in self.maintenance:
            since = usage_since(activities, gear_id, m["date"])
            m["miles_since"] = _miles(since["distance"])
            m["hours_since"] = _hours(since["moving_time"])
            m["cost_per_mile"] = _cost_per(m["cost"], m["miles_since"])
        self.maintenance_cost = sum(m["cost"] for m in self.maintenance)

        self.components = []
        for c in components:
            if c["gear_id"] != gear_id:
                continue
            c = dict(c)
            ct = component_totals(activities, c)
            c["miles"] = _miles(ct["distance"])
            c["hours"] = _hours(ct["moving_time"])
            c["cost_per_mile"] = _cost_per(c["cost"], c["miles"])
            self.components.append(c)
        self.components.sort(key=lambda c: c["installed"], reverse=True)
        self.component_cost = sum(c["cost"] for c in self.components)

        self.total_cost = (self.purchase_price or 0) + self.maintenance_cost + self.component_cost
        self.cost_per_mile = _cost_per(self.total_cost, self.miles)
        self.cost_per_hour = _cost_per(self.total_cost, self.hours)
        self.miles_since_service = miles_since_service(activities, gear_id, self.maintenance)


def build_gear_report(activities, gear, maintenance, components):
    """Build a GearReport per gear item, active first, then by miles descending."""
    totals = gear_totals(activities)
    reports = []
    for gear_id in set(totals) | set(gear):
        entry = gear.get(gear_id, {})
        t = totals.get(gear_id, {"distance": 0, "moving_time": 0, "count": 0})
        reports.append(GearReport(gear_id, entry, t, activities, maintenance, components))
    reports.sort(key=lambda r: (r.retired, -r.miles))
    return reports
