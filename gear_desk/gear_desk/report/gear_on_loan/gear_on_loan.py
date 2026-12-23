import frappe
from frappe import _
from frappe.utils import date_diff, getdate


def execute(filters=None):
	return get_columns(), get_rows(frappe._dict(filters or {}))


def get_columns():
	return [
		{"fieldname": "request", "label": _("Request"), "fieldtype": "Link", "options": "Gear Request", "width": 120},
		{"fieldname": "requested_by", "label": _("Requested By"), "fieldtype": "Link", "options": "User", "width": 220},
		{"fieldname": "gear_item", "label": _("Gear Item"), "fieldtype": "Link", "options": "Gear Item", "width": 200},
		{"fieldname": "quantity", "label": _("Quantity"), "fieldtype": "Int", "width": 90},
		{"fieldname": "to_date", "label": _("Due Back"), "fieldtype": "Date", "width": 110},
		{"fieldname": "days_overdue", "label": _("Days Overdue"), "fieldtype": "Int", "width": 120},
	]


def get_rows(filters):
	request = frappe.qb.DocType("Gear Request")
	line = frappe.qb.DocType("Gear Request Item")
	today = getdate()
	query = (
		frappe.qb.from_(line)
		.join(request)
		.on(line.parent == request.name)
		.select(
			request.name.as_("request"), request.requested_by, line.gear_item, line.quantity, request.to_date
		)
		.where(request.docstatus == 1)
		.where(request.returned_on.isnull())
		.where(request.from_date <= today)
		.orderby(request.to_date)
		.orderby(request.name)
		.orderby(line.idx)
	)
	if filters.gear_item:
		query = query.where(line.gear_item == filters.gear_item)
	if filters.only_overdue:
		query = query.where(request.to_date < today)

	rows = query.run(as_dict=True)
	for row in rows:
		row.days_overdue = max(date_diff(today, row.to_date), 0)
	return rows
