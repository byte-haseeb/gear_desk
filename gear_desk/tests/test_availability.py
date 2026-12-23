"""peak_in_use is plain arithmetic, so these tests don't touch the database."""

import unittest
from datetime import date

from gear_desk.availability import peak_in_use

MON, TUE, WED, THU, FRI = (date(2027, 3, day) for day in range(1, 6))


class TestPeakInUse(unittest.TestCase):
	def test_nothing_booked(self):
		self.assertEqual(peak_in_use([], MON, FRI), 0)

	def test_loans_on_different_days_are_not_added_up(self):
		self.assertEqual(peak_in_use([(MON, TUE, 1), (THU, FRI, 1)], MON, FRI), 1)

	def test_loans_that_overlap_are_added_up(self):
		self.assertEqual(peak_in_use([(MON, WED, 2), (WED, FRI, 1)], MON, FRI), 3)

	def test_the_last_day_still_counts_as_out(self):
		self.assertEqual(peak_in_use([(MON, WED, 1)], WED, FRI), 1)
		self.assertEqual(peak_in_use([(MON, WED, 1)], THU, FRI), 0)

	def test_open_ended_loan_runs_to_the_end(self):
		self.assertEqual(peak_in_use([(MON, None, 1), (FRI, FRI, 1)], WED, FRI), 2)

	def test_loans_outside_the_period_are_ignored(self):
		self.assertEqual(peak_in_use([(MON, MON, 5), (FRI, FRI, 5)], TUE, THU), 0)
