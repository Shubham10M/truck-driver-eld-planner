from datetime import datetime

from django.test import SimpleTestCase

from trips.services import hos_calculator as hos

CURRENT = (34.0, -118.0)
PICKUP = (34.5, -117.0)
DROPOFF = (35.0, -116.0)


class ShortTripTests(SimpleTestCase):
    def test_short_trip_needs_no_rest(self):
        segments, stops = hos.plan_hos_schedule(
            CURRENT, PICKUP, DROPOFF,
            leg1_distance_miles=50, leg1_duration_hours=1,
            leg2_distance_miles=100, leg2_duration_hours=2,
            current_cycle_used_hours=0,
            start_datetime=datetime(2026, 1, 5, 6, 0),
        )
        statuses = [s.status for s in segments]
        self.assertEqual(statuses, [hos.DRIVING, hos.ON_DUTY, hos.DRIVING, hos.ON_DUTY])
        total_driving = sum(s.duration_hours for s in segments if s.status == hos.DRIVING)
        self.assertAlmostEqual(total_driving, 3.0, places=3)
        self.assertEqual(stops[0].stop_type, "pickup")
        self.assertEqual(stops[1].stop_type, "dropoff")


class BreakRuleTests(SimpleTestCase):
    def test_break_inserted_after_8_hours_driving(self):
        # 450 miles at 50 mph = 9 hours driving, crosses the 8-hour break trigger.
        segments, stops = hos.plan_hos_schedule(
            CURRENT, PICKUP, DROPOFF,
            leg1_distance_miles=450, leg1_duration_hours=9,
            leg2_distance_miles=0.001, leg2_duration_hours=0.001,
            current_cycle_used_hours=0,
            start_datetime=datetime(2026, 1, 5, 6, 0),
        )
        break_segments = [s for s in segments if s.status == hos.OFF_DUTY and s.duration_hours < 1]
        self.assertEqual(len(break_segments), 1)
        self.assertAlmostEqual(break_segments[0].duration_hours, 0.5, places=3)
        break_stops = [s for s in stops if s.stop_type == "break"]
        self.assertEqual(len(break_stops), 1)


class ElevenHourAndResetTests(SimpleTestCase):
    def test_ten_hour_reset_inserted_for_long_leg(self):
        # 700 miles at 50 mph = 14 hours of driving in one leg -> must hit the
        # 8-hr break, then the 11-hr driving limit, then a 10-hr reset.
        segments, stops = hos.plan_hos_schedule(
            CURRENT, PICKUP, DROPOFF,
            leg1_distance_miles=700, leg1_duration_hours=14,
            leg2_distance_miles=0.001, leg2_duration_hours=0.001,
            current_cycle_used_hours=0,
            start_datetime=datetime(2026, 1, 5, 6, 0),
        )
        total_driving = sum(s.duration_hours for s in segments if s.status == hos.DRIVING)
        self.assertAlmostEqual(total_driving, 14.0, places=2)

        reset_segments = [s for s in segments if s.status == hos.OFF_DUTY and s.duration_hours >= 10]
        self.assertEqual(len(reset_segments), 1)

        break_segments = [s for s in segments if s.status == hos.OFF_DUTY and s.duration_hours < 1]
        self.assertEqual(len(break_segments), 1)

        # No single driving segment should exceed the 11-hour limit.
        for s in segments:
            if s.status == hos.DRIVING:
                self.assertLessEqual(s.duration_hours, hos.MAX_DRIVING_PER_PERIOD_HOURS + 1e-6)

        rest_stops = [s for s in stops if s.stop_type == "rest"]
        self.assertEqual(len(rest_stops), 1)


class CycleRestartTests(SimpleTestCase):
    def test_34_hour_restart_when_cycle_exhausted(self):
        # current_cycle_used=68 leaves exactly 2 hrs of cycle capacity; the
        # 100-mile/2-hour leg1 exactly exhausts it, so the pickup task (1 hr
        # on-duty) must trigger a 34-hour restart first.
        segments, stops = hos.plan_hos_schedule(
            CURRENT, PICKUP, DROPOFF,
            leg1_distance_miles=100, leg1_duration_hours=2,
            leg2_distance_miles=50, leg2_duration_hours=1,
            current_cycle_used_hours=68,
            start_datetime=datetime(2026, 1, 5, 6, 0),
        )
        restart_segments = [s for s in segments if s.duration_hours >= hos.RESTART_DURATION_HOURS - 1e-6]
        self.assertEqual(len(restart_segments), 1)
        restart_stops = [s for s in stops if s.stop_type == "restart"]
        self.assertEqual(len(restart_stops), 1)


class FuelStopTests(SimpleTestCase):
    def test_fuel_stop_inserted_past_1000_miles(self):
        segments, stops = hos.plan_hos_schedule(
            CURRENT, PICKUP, DROPOFF,
            leg1_distance_miles=1200, leg1_duration_hours=20,
            leg2_distance_miles=0.001, leg2_duration_hours=0.001,
            current_cycle_used_hours=0,
            start_datetime=datetime(2026, 1, 5, 6, 0),
        )
        fuel_stops = [s for s in stops if s.stop_type == "fuel"]
        self.assertGreaterEqual(len(fuel_stops), 1)
        total_driving = sum(s.duration_hours for s in segments if s.status == hos.DRIVING)
        self.assertAlmostEqual(total_driving, 20.0, places=1)


class FuelStopAcrossLegsTests(SimpleTestCase):
    def test_fuel_counter_carries_across_legs(self):
        # Neither leg alone reaches 1000 miles, but the combined trip does,
        # so a fuel stop must still be inserted somewhere across the two legs.
        segments, stops = hos.plan_hos_schedule(
            CURRENT, PICKUP, DROPOFF,
            leg1_distance_miles=600, leg1_duration_hours=10,
            leg2_distance_miles=600, leg2_duration_hours=10,
            current_cycle_used_hours=0,
            start_datetime=datetime(2026, 1, 5, 6, 0),
        )
        fuel_stops = [s for s in stops if s.stop_type == "fuel"]
        self.assertGreaterEqual(len(fuel_stops), 1)


class DailyLogSplitTests(SimpleTestCase):
    def test_split_across_midnight(self):
        segments, _ = hos.plan_hos_schedule(
            CURRENT, PICKUP, DROPOFF,
            leg1_distance_miles=700, leg1_duration_hours=14,
            leg2_distance_miles=50, leg2_duration_hours=1,
            current_cycle_used_hours=0,
            start_datetime=datetime(2026, 1, 5, 18, 0),
        )
        daily_logs = hos.split_into_daily_logs(segments)
        self.assertGreaterEqual(len(daily_logs), 2)
        for day in daily_logs:
            for piece in day["segments"]:
                self.assertGreaterEqual(piece["start_hour"], 0)
                self.assertLessEqual(piece["end_hour"], 24)
            total = sum(v for v in day["totals"].values())
            self.assertLessEqual(total, 24 + 1e-6)

    def test_summarize(self):
        segments, _ = hos.plan_hos_schedule(
            CURRENT, PICKUP, DROPOFF,
            leg1_distance_miles=50, leg1_duration_hours=1,
            leg2_distance_miles=100, leg2_duration_hours=2,
            current_cycle_used_hours=0,
            start_datetime=datetime(2026, 1, 5, 6, 0),
        )
        summary = hos.summarize(segments, 50, 100)
        self.assertEqual(summary["total_distance_miles"], 150.0)
        self.assertAlmostEqual(summary["total_driving_hours"], 3.0, places=2)
        self.assertAlmostEqual(summary["total_on_duty_hours"], 2.0, places=2)
        self.assertEqual(summary["estimated_days"], 1)
