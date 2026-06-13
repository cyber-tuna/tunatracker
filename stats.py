import datetime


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

    @staticmethod
    def _miles(meters):
        return int(meters * 0.000621371)

    @staticmethod
    def _hours(seconds):
        return int(seconds / 3600)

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
