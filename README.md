# gear_desk

[![ci](https://github.com/byte-haseeb/gear_desk/actions/workflows/ci.yml/badge.svg)](https://github.com/byte-haseeb/gear_desk/actions/workflows/ci.yml)

A small Frappe 15 app for lending out shared equipment such as laptops and cameras. Someone asks for gear for certain dates, a manager approves it, and the app refuses to lend more units than there are.

This is a public demo from December 2026, built with Claude Code. My Frappe code from work is under NDA, and none of it is here. The app runs on Frappe alone and doesn't need ERPNext.

## What's in it

| Part | Where |
|---|---|
| DocTypes: Gear Item, Gear Request, and a child table for the requested items | `gear_desk/gear_desk/doctype` |
| Workflow: Draft, Pending Approval, Approved or Rejected, Returned | `gear_desk/fixtures` |
| REST API: check availability, create a request | `gear_desk/api.py` |
| Form script: warns about a shortage while the form is being filled in | `doctype/gear_request/gear_request.js` |
| Script report: what is on loan and how late it is | `gear_desk/gear_desk/report/gear_on_loan` |
| Print format: a handover slip | `gear_desk/gear_desk/print_format/gear_handover_slip` |

There are two roles. A Gear User creates requests and sees only their own. A Gear Manager sees all of them, approves or rejects, and marks gear as returned.

## How it decides

Availability looks at the busiest day in the period. If one camera is out Monday to Tuesday and another Thursday to Friday, a request for the whole week overlaps both, but only one is ever out at a time. `peak_in_use` finds the highest number out on any single day.

Overdue gear counts as out. Once the due date passes, the units stay unavailable until a manager marks them returned.

The approval rules are checked on the server too. Frappe's workflow stops people from approving their own request when they press the button. A manager could still submit the document through the REST API, so `before_submit` checks the same rule. The server also refuses changes from the requester once the request has been sent.

Stock is checked again on approval. Two requests can both be valid when they are sent. Approval locks the item rows and reads the bookings with a locking read, so the second one is refused if the first took the last unit.

## Try it

You need a [bench](https://docs.frappe.io/framework/user/en/installation) with Frappe 15.

```
bench get-app https://github.com/byte-haseeb/gear_desk
bench --site your-site install-app gear_desk
```

Give your users the Gear User or Gear Manager role, add a few Gear Items, then create a Gear Request.

## REST API

```
GET /api/method/gear_desk.api.check_availability?gear_item=Camera&from_date=2027-03-01&to_date=2027-03-05
```

```
POST /api/method/gear_desk.api.request_gear
{"items": [{"gear_item": "Camera", "quantity": 1}], "from_date": "2027-03-01", "to_date": "2027-03-05", "purpose": "Product shoot"}
```

Both need a signed-in user or an API key, and both respect the roles above.

## Tests

```
bench --site your-test-site run-tests --app gear_desk
```

CI builds a bench, installs the app on a new site with MariaDB and Redis, runs the tests, and then migrates twice to check that the fixtures load again.

## Known gaps

- The tests call the API functions from Python, not over HTTP.
- No test runs two approvals at the same moment, so the locking is untested.
- The form script is only checked for syntax.
- There are no reminders for overdue gear yet.

## License

MIT
