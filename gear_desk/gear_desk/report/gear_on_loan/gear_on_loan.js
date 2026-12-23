frappe.query_reports["Gear On Loan"] = {
	filters: [
		{ fieldname: "gear_item", label: __("Gear Item"), fieldtype: "Link", options: "Gear Item" },
		{ fieldname: "only_overdue", label: __("Only Overdue"), fieldtype: "Check" },
	],
};
