# QA-03 — Customer Inquiry Routing and Data Isolation

**Author:** Amar Al Balkhi  
**Release:** Fall Release 1  
**Date:** December 8, 2026  
**Application version:** `c8f74d4829abd062f6e3f15f77d2179f6ca2225c` (recorded during initial setup; not independently rechecked for QA-03)  
**Environment:** Windows, Chrome, local offline rehearsal, port 8002; synthetic data and simulated sign-in.

## Objective
Verify that a customer inquiry reaches the intended dealership's operator inbox, preserves the submitted message and contact information, and does not appear in another dealership's inbox.

## Test data
- Target: Lakefront Motors
- Other dealership: Ridgeway Auto
- Message: QA-03 TEST — I would like to schedule a test drive for the 2022 Toyota Camry at Lakefront Motors. This is a synthetic QA inquiry.
- Contact: qa03-customer@example.invalid

## Procedure and results

| Step | Expected result | Actual result | Status |
|---|---|---|---|
| Open Lakefront Motors operator workspace and select Inquiries | Baseline inbox is visible | Inbox displayed zero inquiries and “You're all caught up.” | PASS |
| Open Lakefront customer site and select Ask staff to follow up | Inquiry form opens | Form displayed with empty contact field, unchecked consent and disabled send button | PASS |
| Enter synthetic message and email; select consent | Submission becomes available | Send inquiry to staff became enabled | PASS |
| Submit inquiry and open Lakefront operator inbox | New inquiry appears in intended inbox | Count increased from zero to one; exact message and contact appeared under Vehicle shopping consultation | PASS |
| Inspect inquiry status | New inquiry is Open | Status displayed Open; timestamp December 8, 2026, 7:03:51 AM | PASS |
| Sign into Ridgeway Auto and inspect Inquiries | Lakefront test inquiry is absent | Tester manually confirmed that Ridgeway did not receive the Lakefront inquiry | PASS — tester verified |

## Screenshot evidence

1. [Lakefront inbox before submission](screenshots/QA03-01-Lakefront-Inbox-Before.png)
2. [Inquiry form before entering test data](screenshots/QA03-02-Inquiry-Form-Before.png)
3. [Completed inquiry form and consent](screenshots/QA03-03-Inquiry-Ready-To-Submit.png)
4. [Lakefront inquiry received](screenshots/QA03-05-Lakefront-Inquiry-Received.png)
5. [Ridgeway inbox isolation](screenshots/QA03-06-Ridgeway-Inbox-Isolation.png) — screenshot captured by tester for inclusion with the submission.

## Conclusion
**Result: PASS for the tested owner-workspace inquiry routing scenario.** The inquiry reached Lakefront Motors, retained the synthetic message and contact, and was reported absent from Ridgeway Auto's inbox. No functional blocker was reported. The separate customer-side submission confirmation was not captured in the available evidence; successful delivery is demonstrated by the receiving inbox. The Ridgeway result is based on the tester's manual verification. Independent staff-role access, direct API authorization and production database isolation were not tested. The form observations do not independently establish server-side consent enforcement. No paid AI requests or production data access were required for this scenario.

## Remaining scope
The separate subsequent private-edit check from QA-01 remains pending. This report does not claim comprehensive security coverage.
