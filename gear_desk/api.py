"""REST endpoints, called as /api/method/gear_desk.api.<name>."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import getdate

from gear_desk.availability import units_free


@frappe.whitelist(methods=["GET"])
def check_availability(gear_item: str, from_date: str, to_date: str) -> dict:
	"""Say how many units of an item are free for the whole period."""
	frappe.has_permission("Gear Item", "read", throw=True)
	if not frappe.db.exists("Gear Item", gear_item):
		frappe.throw(frappe._("No gear item called {0}").format(gear_item), frappe.DoesNotExistError)

	if getdate(to_date) < getdate(from_date):
		frappe.throw(frappe._("To Date can't be before From Date."))

	return {
		"gear_item": gear_item,
		"from_date": from_date,
		"to_date": to_date,
		"free": units_free(gear_item, from_date, to_date),
	}


@frappe.whitelist(methods=["POST"])
def request_gear(items: str | list, from_date: str, to_date: str, purpose: str) -> dict:
	"""Create a request for the signed-in user and send it for approval.

	items is a list such as [{"gear_item": "Camera", "quantity": 1}]. The insert and the workflow
	step run in one transaction, so a request that can't be sent is not left behind as a draft.
	"""
	items = frappe.parse_json(items)
	if not isinstance(items, list) or not all(isinstance(row, dict) for row in items):
		frappe.throw(frappe._("items must be a list of objects with gear_item and quantity."))

	request = frappe.get_doc(
		{
			"doctype": "Gear Request",
			"purpose": purpose,
			"from_date": from_date,
			"to_date": to_date,
			"items": [
				{"gear_item": row.get("gear_item"), "quantity": row.get("quantity")} for row in items
			],
		}
	).insert()
	apply_workflow(request, "Send for Approval")

	return {
		"name": request.name,
		"workflow_state": frappe.db.get_value("Gear Request", request.name, "workflow_state"),
	}
