import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, today


def day(offset: int) -> str:
	return add_days(today(), offset)


def make_user(name: str, *roles: str) -> str:
	email = f"{name}@gear-desk.test"
	if not frappe.db.exists("User", email):
		user = frappe.new_doc("User")
		user.update({"email": email, "first_name": name, "send_welcome_email": 0})
		for role in roles:
			user.append("roles", {"role": role})
		user.insert(ignore_permissions=True)
	return email


class GearDeskTestCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.asma = make_user("asma", "Gear User")
		cls.bilal = make_user("bilal", "Gear User")
		cls.manager = make_user("manager", "Gear User", "Gear Manager")
		cls.other_manager = make_user("other-manager", "Gear User", "Gear Manager")
		cls.outsider = make_user("outsider")

	def setUp(self):
		self.addCleanup(frappe.set_user, "Administrator")
		self.item = self.make_item(quantity=2)

	def make_item(self, quantity=1, is_active=1):
		frappe.set_user("Administrator")
		return (
			frappe.get_doc(
				{
					"doctype": "Gear Item",
					"item_name": f"Camera {frappe.generate_hash(length=8)}",
					"total_quantity": quantity,
					"is_active": is_active,
				}
			)
			.insert()
			.name
		)

	def draft(self, user=None, first=1, last=3, quantity=1, items=None):
		frappe.set_user(user or self.asma)
		return frappe.get_doc(
			{
				"doctype": "Gear Request",
				"purpose": "Product shoot",
				"from_date": day(first),
				"to_date": day(last),
				"items": items or [{"gear_item": self.item, "quantity": quantity}],
			}
		).insert()

	def act(self, user, request, action):
		"""Press a workflow button as user and return the saved request."""
		frappe.set_user(user)
		apply_workflow(frappe.get_doc("Gear Request", request.name), action)
		return frappe.get_doc("Gear Request", request.name)

	def sent(self, **kwargs):
		request = self.draft(**kwargs)
		return self.act(request.owner, request, "Send for Approval")

	def approved(self, **kwargs):
		return self.act(self.manager, self.sent(**kwargs), "Approve")

	def make_overdue(self, request, days=2):
		"""Move an approved request into the past, which the form doesn't allow."""
		frappe.db.set_value("Gear Request", request.name, {"from_date": day(-days - 3), "to_date": day(-days)})

	def today(self):
		return getdate()
