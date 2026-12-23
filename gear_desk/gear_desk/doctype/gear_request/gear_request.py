import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, getdate, today

from gear_desk.availability import units_free


class NotEnoughGear(frappe.ValidationError):
	pass


class GearRequest(Document):
	def validate(self):
		self.requested_by = self.owner
		self.check_not_locked()
		self.check_dates()
		self.check_items()
		if self.workflow_state == "Pending Approval":
			self.check_stock()

	def before_submit(self):
		# The workflow enforces these two rules only when its buttons are used. Anyone with submit
		# permission can also submit through the REST API, so they are checked here as well.
		if self.workflow_state != "Approved":
			frappe.throw(_("Use the Approve action to approve a request."))
		if self.owner == frappe.session.user and frappe.session.user != "Administrator":
			frappe.throw(_("You can't approve your own request."), frappe.PermissionError)
		# Stock may have gone to someone else since the request was sent.
		self.check_stock(lock=True)

	def before_update_after_submit(self):
		before = self.get_doc_before_save()
		self.returned_on = before.returned_on if before else None
		if self.workflow_state == "Returned" and not self.returned_on:
			self.returned_on = today()

	def check_not_locked(self):
		"""Stop the requester from changing a request that is waiting for approval."""
		before = self.get_doc_before_save()
		if not before or before.workflow_state != "Pending Approval":
			return
		if "Gear Manager" not in frappe.get_roles():
			frappe.throw(_("This request is waiting for approval and can't be changed."), frappe.PermissionError)

	def check_dates(self):
		if getdate(self.to_date) < getdate(self.from_date):
			frappe.throw(_("To Date can't be before From Date."))
		if self.has_value_changed("from_date") and getdate(self.from_date) < getdate():
			frappe.throw(_("From Date can't be in the past."))

	def check_items(self):
		seen = set()
		for row in self.items:
			if cint(row.quantity) < 1:
				frappe.throw(_("Row {0}: quantity must be at least 1.").format(row.idx))
			if row.gear_item in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.gear_item))
			seen.add(row.gear_item)
			if not frappe.db.get_value("Gear Item", row.gear_item, "is_active"):
				frappe.throw(_("Row {0}: {1} is not available for loan.").format(row.idx, row.gear_item))

	def check_stock(self, lock=False):
		# Sorted, so two approvals that share items lock them in the same order and can't deadlock
		# on the item rows.
		for row in sorted(self.items, key=lambda row: row.gear_item):
			free = units_free(row.gear_item, self.from_date, self.to_date, exclude=self.name, lock=lock)
			if cint(row.quantity) > free:
				frappe.throw(
					_("{0}: {1} requested, {2} free for these dates.").format(row.gear_item, row.quantity, free),
					NotEnoughGear,
				)
