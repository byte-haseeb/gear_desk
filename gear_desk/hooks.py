app_name = "gear_desk"
app_title = "Gear Desk"
app_publisher = "Abdul Haseeb"
app_description = "Lend out shared equipment, with approvals and an availability check"
app_email = "abdulhaseeb73701@gmail.com"
app_license = "mit"

# "Approved", "Rejected", "Approve" and "Reject" already ship with Frappe,
# so only the states and actions this app adds are exported.
fixtures = [
	{"dt": "Workflow State", "filters": [["name", "in", ["Draft", "Pending Approval", "Returned"]]]},
	{
		"dt": "Workflow Action Master",
		"filters": [["name", "in", ["Send for Approval", "Reopen", "Mark Returned"]]],
	},
	{"dt": "Workflow", "filters": [["name", "=", "Gear Request Approval"]]},
]
