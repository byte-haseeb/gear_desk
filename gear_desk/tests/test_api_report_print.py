import json

import frappe
from frappe.desk.query_report import run as run_report

from gear_desk.api import check_availability, request_gear
from gear_desk.gear_desk.doctype.gear_request.gear_request import NotEnoughGear
from gear_desk.tests.utils import GearDeskTestCase, day


class TestApi(GearDeskTestCase):
	def test_check_availability(self):
		self.approved(quantity=1)
		frappe.set_user(self.bilal)
		self.assertEqual(check_availability(self.item, day(1), day(2))["free"], 1)

	def test_check_availability_needs_a_gear_role(self):
		frappe.set_user(self.outsider)
		with self.assertRaises(frappe.PermissionError):
			check_availability(self.item, day(1), day(2))

	def test_check_availability_for_an_unknown_item(self):
		frappe.set_user(self.asma)
		with self.assertRaises(frappe.DoesNotExistError):
			check_availability("No such item", day(1), day(2))

	def test_request_gear_sends_the_request(self):
		frappe.set_user(self.asma)
		items = [{"gear_item": self.item, "quantity": 2}]
		result = request_gear(json.dumps(items), day(1), day(2), "Workshop")
		self.assertEqual(result["workflow_state"], "Pending Approval")
		self.assertEqual(frappe.db.get_value("Gear Request", result["name"], "requested_by"), self.asma)

	def test_request_gear_refuses_too_many(self):
		frappe.set_user(self.asma)
		with self.assertRaises(NotEnoughGear):
			request_gear([{"gear_item": self.item, "quantity": 3}], day(1), day(2), "Workshop")

	def test_request_gear_needs_a_gear_role(self):
		frappe.set_user(self.outsider)
		with self.assertRaises(frappe.PermissionError):
			request_gear([{"gear_item": self.item, "quantity": 1}], day(1), day(2), "Workshop")


class TestReport(GearDeskTestCase):
	def report(self, **filters):
		frappe.set_user(self.manager)
		rows = run_report("Gear On Loan", filters={"gear_item": self.item, **filters})["result"]
		return {row["request"]: row["days_overdue"] for row in rows}

	def test_lists_what_is_out_and_how_late_it_is(self):
		due_today = self.approved(first=0, last=0)
		late = self.approved(first=1, last=2)
		self.make_overdue(late, days=2)
		self.approved(first=5, last=6)  # not handed out yet

		self.assertEqual(self.report(), {late.name: 2, due_today.name: 0})
		self.assertEqual(self.report(only_overdue=1), {late.name: 2})

		self.act(self.manager, late, "Mark Returned")
		self.assertEqual(self.report(), {due_today.name: 0})

	def test_gear_user_cannot_open_it(self):
		frappe.set_user(self.asma)
		with self.assertRaises(frappe.PermissionError):
			run_report("Gear On Loan")


class TestPrintFormat(GearDeskTestCase):
	def test_slip_shows_the_items_and_escapes_text(self):
		request = self.draft()
		request.purpose = "Shoot <b>A</b> & B"
		request.save()
		html = frappe.get_print("Gear Request", request.name, "Gear Handover Slip")
		self.assertIn(request.name, html)
		self.assertIn(self.item, html)
		self.assertNotIn("<b>A</b>", html)
