frappe.ui.form.on("Gear Request", {
	setup(frm) {
		frm.set_query("gear_item", "items", () => ({ filters: { is_active: 1 } }));
	},
	from_date: check_all_rows,
	to_date: check_all_rows,
});

frappe.ui.form.on("Gear Request Item", {
	gear_item: (frm, cdt, cdn) => warn_if_short(frm, locals[cdt][cdn]),
	quantity: (frm, cdt, cdn) => warn_if_short(frm, locals[cdt][cdn]),
});

function check_all_rows(frm) {
	(frm.doc.items || []).forEach((row) => warn_if_short(frm, row));
}

// An early warning while the form is being filled in. The server makes the real decision.
async function warn_if_short(frm, row) {
	const { from_date, to_date } = frm.doc;
	if (!row.gear_item || !from_date || !to_date || to_date < from_date) return;

	const { message } = await frappe.call({
		method: "gear_desk.api.check_availability",
		type: "GET",
		args: { gear_item: row.gear_item, from_date, to_date },
	});
	if (row.quantity > message.free) {
		frappe.show_alert({
			message: __("{0}: only {1} free for these dates", [
				frappe.utils.escape_html(row.gear_item),
				message.free,
			]),
			indicator: "orange",
		});
	}
}
