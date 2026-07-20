"""
Hours-of-Service (HOS) trip simulator for a property-carrying driver on the
70-hrs/8-day cycle, with no adverse driving conditions.

Rules applied (49 CFR 395, simplified for a single-trip planner that only
knows the driver's *current* cycle hours used, not their full 8-day history):

- 11-hour driving limit per duty period (after 10+ consecutive hrs off).
- 14-hour on-duty window: driving must stop 14 hours after coming on duty;
  the window is wall-clock time and is NOT paused by breaks.
- 30-minute break required after 8 cumulative hours of driving; satisfied by
  any non-driving period of >= 30 minutes (off duty, sleeper berth, or
  on-duty-not-driving), per the FMCSA's 2020 rule update.
- 70-hour/8-day cycle limit, tracked as a single running total seeded by
  `current_cycle_used`. When exhausted, a 34-hour restart is inserted
  (there is no rolling 8-day recap since we don't have prior-day history).
- 10 consecutive hours off duty resets the 11-hour/14-hour duty period.
- 1 hour on-duty (not driving) at pickup and at dropoff.
- A fuel stop (assumed 30 minutes, on-duty not driving) at least every
  1,000 miles.

Average speed for a leg is derived from the routing API's own
distance/duration for that leg and assumed constant along it -- a
reasonable simplification for planning purposes.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

OFF_DUTY = "off_duty"
SLEEPER_BERTH = "sleeper_berth"
DRIVING = "driving"
ON_DUTY = "on_duty"

MAX_DRIVING_PER_PERIOD_HOURS = 11.0
MAX_DUTY_WINDOW_HOURS = 14.0
BREAK_REQUIRED_AFTER_DRIVING_HOURS = 8.0
BREAK_DURATION_HOURS = 0.5
MIN_OFF_DUTY_RESET_HOURS = 10.0
MAX_CYCLE_HOURS = 70.0
RESTART_DURATION_HOURS = 34.0
FUEL_INTERVAL_MILES = 1000.0
FUEL_STOP_DURATION_HOURS = 0.5
PICKUP_DROPOFF_DURATION_HOURS = 1.0

EPS = 1e-6
MAX_ITERATIONS = 2000


@dataclass
class Segment:
    status: str
    start: datetime
    end: datetime
    note: str = ""

    @property
    def duration_hours(self):
        return (self.end - self.start).total_seconds() / 3600.0


@dataclass
class Stop:
    stop_type: str
    label: str
    lat: float
    lng: float
    arrival: datetime
    departure: datetime

    @property
    def duration_hours(self):
        return (self.departure - self.arrival).total_seconds() / 3600.0


@dataclass
class _SimState:
    clock: datetime
    cycle_hours_used: float
    drive_hours_in_period: float = 0.0
    drive_hours_since_break: float = 0.0
    miles_since_fuel: float = 0.0
    duty_window_start: datetime = None
    segments: list = field(default_factory=list)
    stops: list = field(default_factory=list)

    def __post_init__(self):
        if self.duty_window_start is None:
            self.duty_window_start = self.clock


def _interpolate_point(start, end, fraction):
    fraction = max(0.0, min(1.0, fraction))
    lat = start[0] + (end[0] - start[0]) * fraction
    lng = start[1] + (end[1] - start[1]) * fraction
    return lat, lng


class HOSPlanner:
    def __init__(self, current_cycle_used_hours, start_datetime):
        self.state = _SimState(
            clock=start_datetime,
            cycle_hours_used=current_cycle_used_hours,
        )

    def _add_segment(self, status, duration_hours, note=""):
        if duration_hours <= EPS:
            return
        s = self.state
        segment = Segment(status=status, start=s.clock, end=s.clock + timedelta(hours=duration_hours), note=note)
        s.segments.append(segment)
        s.clock = segment.end

        if status == DRIVING:
            s.drive_hours_in_period += duration_hours
            s.drive_hours_since_break += duration_hours
            s.cycle_hours_used += duration_hours
        else:
            if status == ON_DUTY:
                s.cycle_hours_used += duration_hours
            if duration_hours >= BREAK_DURATION_HOURS - EPS:
                s.drive_hours_since_break = 0.0
            if status in (OFF_DUTY, SLEEPER_BERTH) and duration_hours >= MIN_OFF_DUTY_RESET_HOURS - EPS:
                s.drive_hours_in_period = 0.0
                s.duty_window_start = s.clock
            if status in (OFF_DUTY, SLEEPER_BERTH) and duration_hours >= RESTART_DURATION_HOURS - EPS:
                s.cycle_hours_used = 0.0

        return segment

    def _hours_into_duty_window(self):
        return (self.state.clock - self.state.duty_window_start).total_seconds() / 3600.0

    def _ensure_cycle_capacity(self, needed_hours, coords, label):
        """Insert a 34-hour restart if there isn't enough cycle capacity left."""
        if self.state.cycle_hours_used + needed_hours > MAX_CYCLE_HOURS + EPS:
            lat, lng = coords
            arrival = self.state.clock
            self._add_segment(OFF_DUTY, RESTART_DURATION_HOURS, note="34-hour restart (70-hour cycle reached)")
            self.state.stops.append(
                Stop("restart", f"34-hour restart near {label}", lat, lng, arrival, self.state.clock)
            )

    def add_on_duty_task(self, duration_hours, note, coords, stop_type):
        self._ensure_cycle_capacity(duration_hours, coords, note)
        lat, lng = coords
        arrival = self.state.clock
        self._add_segment(ON_DUTY, duration_hours, note=note)
        self.state.stops.append(Stop(stop_type, note, lat, lng, arrival, self.state.clock))

    def drive_leg(self, distance_miles, duration_hours, start_coords, end_coords, leg_label):
        if distance_miles <= EPS or duration_hours <= EPS:
            return

        speed_mph = distance_miles / duration_hours
        miles_driven_in_leg = 0.0
        iterations = 0

        while miles_driven_in_leg < distance_miles - EPS:
            iterations += 1
            if iterations > MAX_ITERATIONS:
                raise RuntimeError("HOS simulation did not converge for leg: %s" % leg_label)

            miles_remaining_leg = distance_miles - miles_driven_in_leg
            hours_remaining_leg = miles_remaining_leg / speed_mph

            avail_11 = MAX_DRIVING_PER_PERIOD_HOURS - self.state.drive_hours_in_period
            avail_14 = MAX_DUTY_WINDOW_HOURS - self._hours_into_duty_window()
            avail_8 = BREAK_REQUIRED_AFTER_DRIVING_HOURS - self.state.drive_hours_since_break
            avail_cycle = MAX_CYCLE_HOURS - self.state.cycle_hours_used
            avail_fuel_miles = FUEL_INTERVAL_MILES - self.state.miles_since_fuel
            avail_fuel_hours = avail_fuel_miles / speed_mph

            limits = {
                "leg_end": hours_remaining_leg,
                "cycle": max(0.0, avail_cycle),
                "window": max(0.0, min(avail_11, avail_14)),
                "break": max(0.0, avail_8),
                "fuel": max(0.0, avail_fuel_hours),
            }
            limiting_key = min(limits, key=limits.get)
            chunk_hours = limits[limiting_key]

            if chunk_hours > EPS:
                self._add_segment(DRIVING, chunk_hours, note=f"Driving ({leg_label})")
                chunk_miles = chunk_hours * speed_mph
                miles_driven_in_leg += chunk_miles
                self.state.miles_since_fuel += chunk_miles

            if limiting_key == "leg_end":
                break

            fraction = min(1.0, miles_driven_in_leg / distance_miles)
            coords = _interpolate_point(start_coords, end_coords, fraction)
            lat, lng = coords
            arrival = self.state.clock

            if limiting_key == "cycle":
                self._add_segment(OFF_DUTY, RESTART_DURATION_HOURS, note="34-hour restart (70-hour cycle reached)")
                self.state.stops.append(
                    Stop("restart", "34-hour restart", lat, lng, arrival, self.state.clock)
                )
            elif limiting_key == "window":
                self._add_segment(OFF_DUTY, MIN_OFF_DUTY_RESET_HOURS, note="Required 10-hour rest break")
                self.state.stops.append(
                    Stop("rest", "10-hour rest break", lat, lng, arrival, self.state.clock)
                )
            elif limiting_key == "break":
                self._add_segment(OFF_DUTY, BREAK_DURATION_HOURS, note="Required 30-minute break")
                self.state.stops.append(
                    Stop("break", "30-minute break", lat, lng, arrival, self.state.clock)
                )
            elif limiting_key == "fuel":
                self._add_segment(ON_DUTY, FUEL_STOP_DURATION_HOURS, note="Fuel stop")
                self.state.stops.append(
                    Stop("fuel", "Fuel stop", lat, lng, arrival, self.state.clock)
                )
                self.state.miles_since_fuel = 0.0


def plan_hos_schedule(
    current_coords,
    pickup_coords,
    dropoff_coords,
    leg1_distance_miles,
    leg1_duration_hours,
    leg2_distance_miles,
    leg2_duration_hours,
    current_cycle_used_hours,
    start_datetime=None,
):
    """Simulate the full trip and return (segments, stops)."""
    if start_datetime is None:
        start_datetime = datetime.now()

    planner = HOSPlanner(current_cycle_used_hours, start_datetime)
    planner.drive_leg(leg1_distance_miles, leg1_duration_hours, current_coords, pickup_coords, "to pickup")
    planner.add_on_duty_task(PICKUP_DROPOFF_DURATION_HOURS, "Pickup", pickup_coords, "pickup")
    planner.drive_leg(leg2_distance_miles, leg2_duration_hours, pickup_coords, dropoff_coords, "to drop-off")
    planner.add_on_duty_task(PICKUP_DROPOFF_DURATION_HOURS, "Drop-off", dropoff_coords, "dropoff")

    return planner.state.segments, planner.state.stops


def split_into_daily_logs(segments):
    """Slice a continuous list of Segments at midnight boundaries into per-day logs."""
    daily = {}

    for segment in segments:
        cursor = segment.start
        while cursor < segment.end:
            day_start = datetime(cursor.year, cursor.month, cursor.day)
            day_end = day_start + timedelta(days=1)
            piece_end = min(segment.end, day_end)

            date_key = day_start.date()
            daily.setdefault(date_key, [])
            daily[date_key].append(
                {
                    "status": segment.status,
                    "start_hour": (cursor - day_start).total_seconds() / 3600.0,
                    "end_hour": (piece_end - day_start).total_seconds() / 3600.0,
                    "note": segment.note,
                }
            )

            cursor = piece_end

    daily_logs = []
    for date_key in sorted(daily.keys()):
        pieces = daily[date_key]
        totals = {OFF_DUTY: 0.0, SLEEPER_BERTH: 0.0, DRIVING: 0.0, ON_DUTY: 0.0}
        for piece in pieces:
            totals[piece["status"]] += piece["end_hour"] - piece["start_hour"]

        daily_logs.append(
            {
                "date": date_key.isoformat(),
                "segments": pieces,
                "totals": {k: round(v, 2) for k, v in totals.items()},
            }
        )

    return daily_logs


def summarize(segments, leg1_distance_miles, leg2_distance_miles):
    totals = {OFF_DUTY: 0.0, SLEEPER_BERTH: 0.0, DRIVING: 0.0, ON_DUTY: 0.0}
    for segment in segments:
        totals[segment.status] += segment.duration_hours

    total_trip_hours = (segments[-1].end - segments[0].start).total_seconds() / 3600.0 if segments else 0.0

    return {
        "total_distance_miles": round(leg1_distance_miles + leg2_distance_miles, 1),
        "total_driving_hours": round(totals[DRIVING], 2),
        "total_on_duty_hours": round(totals[ON_DUTY], 2),
        "total_off_duty_hours": round(totals[OFF_DUTY] + totals[SLEEPER_BERTH], 2),
        "total_trip_hours": round(total_trip_hours, 2),
        "estimated_days": len(split_into_daily_logs(segments)) if segments else 0,
    }
