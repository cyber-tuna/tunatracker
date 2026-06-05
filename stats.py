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
    def __init__(self):
        self.years = set()
        self.activity_types = set()
        self.distance_by_year = {}
        self.total_mileage = 0
        self.total_moving_time = 0

        self.distance_per_activity = {}
        self.distance_per_year = {}
        self.distance_by_year_type = {}

        self.moving_time_per_activity = {}
        self.moving_time_per_year = {}
        self.moving_time_by_year_type = {}

        self.count_per_activity = {}
        self.count_per_year = {}
        self.count_by_year_type = {}

    def add_activity(self, activity):
        year = activity.year
        self.years.add(year)
        self.activity_types.add(activity.activity_type)

        self.distance_by_year.setdefault(activity.activity_type, 0)

        # Tally total distance by activity
        self.distance_per_activity.setdefault(activity.activity_type, 0)
        self.distance_per_activity[activity.activity_type] += activity.distance

        # Tally total distance by year
        self.distance_per_year.setdefault(year, 0)
        self.distance_per_year[year] += activity.distance

        # Tally total moving_time by activity
        self.moving_time_per_activity.setdefault(activity.activity_type, 0)
        self.moving_time_per_activity[activity.activity_type] += activity.moving_time

        # Tally activity count by activity
        self.count_per_activity.setdefault(activity.activity_type, 0)
        self.count_per_activity[activity.activity_type] += 1

        # Tally total moving_time by year
        self.moving_time_per_year.setdefault(year, 0)
        self.moving_time_per_year[year] += activity.moving_time

        # Tally activity count by year
        self.count_per_year.setdefault(year, 0)
        self.count_per_year[year] += 1

        # Tally distance by year type
        year = activity.year
        self.distance_by_year_type.setdefault(year, {})
        self.distance_by_year_type[year].setdefault(activity.activity_type, 0)
        self.distance_by_year_type[year][activity.activity_type] += activity.distance

        # Tally moving time by year type
        self.moving_time_by_year_type.setdefault(year, {})
        self.moving_time_by_year_type[year].setdefault(activity.activity_type, 0)
        self.moving_time_by_year_type[year][activity.activity_type] += activity.moving_time

        # Tally activity count by year type
        self.count_by_year_type.setdefault(year, {})
        self.count_by_year_type[year].setdefault(activity.activity_type, 0)
        self.count_by_year_type[year][activity.activity_type] += 1

    def get_years(self):
        return list(self.years)

    def get_activity_types(self):
        return list(self.activity_types)

    def get_total_distance_by_type(self, act_type):
        return int(self.distance_per_activity[act_type] * 0.000621371)

    def get_total_distance_by_year(self, year):
        return int(self.distance_per_year.get(year, 0) * 0.000621371)

    def get_distance_by_year_type(self, year, act_type):
        return int(self.distance_by_year_type[year].get(act_type,0) * 0.000621371)

    def get_total_moving_time_by_type(self, act_type):
        return int(self.moving_time_per_activity[act_type] / 3600)

    def get_total_moving_time_by_year(self, year):
        return int(self.moving_time_per_year.get(year, 0) / 3600)

    def get_moving_time_by_year_type(self, year, act_type):
        return int(self.moving_time_by_year_type[year].get(act_type,0) / 3600)

    def get_count_by_type(self, act_type):
        return int(self.count_per_activity[act_type])

    def get_count_by_year(self, year):
        return int(self.count_per_year[year])

    def get_count_by_year_type(self, year, act_type):
        return int(self.count_by_year_type[year].get(act_type,0))
