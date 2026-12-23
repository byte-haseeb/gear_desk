"""How many units of an item are free between two dates."""

from collections import defaultdict
from datetime import date, timedelta

import frappe
from frappe.utils import getdate


def peak_in_use(bookings, start: date, end: date) -> int:
	"""Return the most units out on any single day from start to end, both included.

	Each booking is (first_day, last_day, quantity). A last_day of None means the gear is still out
	and nobody knows when it comes back. Adding up every overlapping booking would be simpler, but
	it counts two loans on different days of the same week as if they were out together.
	"""
	change = defaultdict(int)
	for first_day, last_day, quantity in bookings:
		first = max(first_day, start)
		last = end if last_day is None else min(last_day, end)
		if first <= last:
			change[first] += quantity
			change[last + timedelta(days=1)] -= quantity

	in_use = peak = 0
	for day in sorted(change):
		in_use += change[day]
		peak = max(peak, in_use)
	return peak


def units_free(item: str, start, end, exclude: str | None = None, lock: bool = False) -> int:
	"""Return the units of item free on every day from start to end.

	Pass lock=True just before approving. It locks the item row, so two approvals for the same item
	run one after the other, and it reads the bookings with a locking read. A plain read in the same
	transaction could return a snapshot taken before the other approval was committed.
	"""
	start, end = getdate(start), getdate(end)
	total = frappe.db.get_value("Gear Item", item, "total_quantity", for_update=lock) or 0
	return max(total - peak_in_use(_bookings(item, start, end, exclude, lock), start, end), 0)


def _bookings(item, start, end, exclude, lock):
	request = frappe.qb.DocType("Gear Request")
	line = frappe.qb.DocType("Gear Request Item")
	query = (
		frappe.qb.from_(line)
		.join(request)
		.on(line.parent == request.name)
		.select(request.from_date, request.to_date, request.returned_on, line.quantity)
		.where(line.gear_item == item)
		.where(request.docstatus == 1)
		.where(request.from_date <= end)
		.where(request.returned_on.isnull() | (request.returned_on >= start))
	)
	if exclude:
		query = query.where(request.name != exclude)
	if lock:
		query = query.for_update()

	today = getdate()
	for row in query.run(as_dict=True):
		last_day = row.returned_on or row.to_date
		if not row.returned_on and row.to_date < today:
			last_day = None  # overdue: it counts as out until someone marks it returned
		yield row.from_date, last_day, row.quantity
