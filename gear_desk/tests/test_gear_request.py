import frappe
from frappe.model.workflow import WorkflowTransitionError

from gear_desk.availability import units_free
from gear_desk.gear_desk.doctype.gear_request.gear_request import NotEnoughGear
from gear_desk.tests.utils import GearDeskTestCase, day


class TestWorkflow(GearDeskTestCase):
	def test_from_draft_to_returned(self):
		request = self.draft()
		self.assertEqual((request.workflow_state, request.docstatus), ("Draft", 0))
		self.assertEqual(request.requested_by, self.asma)

		request = self.act(self.asma, request, "Send for Approval")
		self.assertEqual((request.workflow_state, request.docstatus), ("Pending Approval", 0))

		request = self.act(self.manager, request, "Approve")
		self.assertEqual((request.workflow_state, request.docstatus), ("Approved", 1))
		self.assertIsNone(request.returned_on)

		request = self.act(self.manager, request, "Mark Returned")
		self.assertEqual((request.workflow_state, request.docstatus), ("Returned", 1))
		self.assertEqual(request.returned_on, self.today())

	def test_rejected_request_can_be_changed_and_sent_again(self):
		request = self.act(self.manager, self.sent(), "Reject")
		request = self.act(self.asma, request, "Reopen")
		request.items[0].quantity = 2
		request.save()
		request = self.act(self.asma, request, "Send for Approval")
		self.assertEqual(request.workflow_state, "Pending Approval")

	def test_gear_user_cannot_approve(self):
		request = self.sent()
		with self.assertRaises(WorkflowTransitionError):
			self.act(self.asma, request, "Approve")

	def test_manager_cannot_approve_their_own_request(self):
		request = self.sent(user=self.manager)
		with self.assertRaises(frappe.ValidationError):
			self.act(self.manager, request, "Approve")
		self.assertEqual(self.act(self.other_manager, request, "Approve").workflow_state, "Approved")

	def test_manager_cannot_approve_their_own_request_by_submitting_it(self):
		request = self.sent(user=self.manager)
		request.workflow_state = "Approved"
		with self.assertRaises(frappe.PermissionError):
			request.submit()

	def test_submit_without_the_approve_action_is_refused(self):
		request = self.sent()
		frappe.set_user(self.manager)
		with self.assertRaisesRegex(frappe.ValidationError, "Use the Approve action"):
			frappe.get_doc("Gear Request", request.name).submit()

	def test_requester_cannot_change_a_request_that_was_sent(self):
		request = self.sent()
		request.items[0].quantity = 2
		with self.assertRaises(frappe.PermissionError):
			request.save()

	def test_gear_user_sees_only_their_own_requests(self):
		mine, other = self.draft(user=self.asma), self.draft(user=self.bilal)
		frappe.set_user(self.asma)
		names = frappe.get_list("Gear Request", pluck="name", limit_page_length=0)
		self.assertIn(mine.name, names)
		self.assertNotIn(other.name, names)
		self.assertFalse(frappe.get_doc("Gear Request", other.name).has_permission("read"))


class TestStock(GearDeskTestCase):
	def test_cannot_send_a_request_for_more_than_is_free(self):
		self.approved(quantity=1)
		request = self.draft(user=self.bilal, quantity=2)
		with self.assertRaises(NotEnoughGear):
			self.act(self.bilal, request, "Send for Approval")

	def test_stock_is_checked_again_on_approval(self):
		first = self.sent(user=self.asma, quantity=2)
		second = self.sent(user=self.bilal, quantity=1)
		self.act(self.manager, first, "Approve")
		with self.assertRaises(NotEnoughGear):
			self.act(self.manager, second, "Approve")

	def test_gear_is_free_again_the_day_after_it_is_due(self):
		self.approved(first=1, last=3, quantity=2)
		self.assertEqual(units_free(self.item, day(3), day(5)), 0)
		self.assertEqual(units_free(self.item, day(4), day(5)), 2)

	def test_overdue_gear_stays_out_until_it_is_returned(self):
		request = self.approved()
		self.make_overdue(request)
		self.assertEqual(units_free(self.item, day(10), day(12)), 1)
		self.act(self.manager, request, "Mark Returned")
		self.assertEqual(units_free(self.item, day(10), day(12)), 2)


class TestValidation(GearDeskTestCase):
	def test_dates(self):
		with self.assertRaisesRegex(frappe.ValidationError, "before From Date"):
			self.draft(first=3, last=1)
		with self.assertRaisesRegex(frappe.ValidationError, "in the past"):
			self.draft(first=-1, last=1)

	def test_quantity_must_be_at_least_one(self):
		with self.assertRaisesRegex(frappe.ValidationError, "at least 1"):
			self.draft(quantity=0)

	def test_same_item_twice(self):
		row = {"gear_item": self.item, "quantity": 1}
		with self.assertRaisesRegex(frappe.ValidationError, "listed twice"):
			self.draft(items=[row, dict(row)])

	def test_inactive_item(self):
		retired = self.make_item(is_active=0)
		with self.assertRaisesRegex(frappe.ValidationError, "not available for loan"):
			self.draft(items=[{"gear_item": retired, "quantity": 1}])
