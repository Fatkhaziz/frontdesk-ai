# QA-02 — Dealership Data Isolation and Vehicle Comparison

**Author:** Amar Al Balkhi  
**Release:** Fall Release 1  
**Date:** December 8, 2026  
**Application version:** `c8f74d4829abd062f6e3f15f77d2179f6ca2225c` (recorded during initial setup; not independently rechecked for QA-02)  
**Environment:** Windows, Chrome, local offline rehearsal, port 8002

## Objective

Verify storefront-level separation of inventory and FAQs, vehicle comparison accuracy, and selection reset when navigating between dealerships.

## Reproduction steps and results

| Step | Expected result | Actual result | Status |
|---|---|---|---|
| Open Lakefront Motors inventory and FAQs | Only its own listings and FAQs appear | Five sample listings and the test-drive FAQ appeared | PASS — UI level only |
| Open Ridgeway Auto inventory and FAQs | Separate inventory and FAQ | Chevrolet Bolt EV and Kia Telluride, with a different FAQ | PASS — UI level only |
| Open Compare without selecting vehicles | Comparison requires at least two vehicles | Both storefronts displayed the minimum-selection prompt | PASS |
| Select Honda Accord and Toyota Camry at Lakefront and open Compare | Two selected vehicles, accurate published facts | Both displayed at $23,500 and 42,000 miles; price difference $0.00 | PASS |
| Navigate via All dealerships to Ridgeway without clearing selections or refreshing | Previous selections reset; no Lakefront vehicles shown | Ridgeway inventory had unchecked boxes and Compare displayed the minimum-selection prompt | CONDITIONAL PASS — navigation method requires verification |
| Select Chevrolet Bolt EV and Kia Telluride at Ridgeway and open Compare | Only Ridgeway selections, accurate price difference | Vehicles displayed at $21,800 and $28,400; price difference $6,600 | PASS |
| Review unspecified vehicle attributes | Missing fields labeled rather than invented | Multiple fields displayed Not provided | PASS |

## Additional observations

- AI chat was unavailable in the offline rehearsal, as expected. AI explanation buttons were disabled; live AI behavior was not tested.
- No functional blocker was observed for the non-AI comparison workflow.
- Screenshot evidence supports application-level storefront behavior only, not database-level tenant isolation or production readiness.
- The selection reset was visually observed as an empty state following the Lakefront comparison. A full pass requires verification that no manual clearing or page refresh occurred.
- Subsequent private-edit testing remains pending under QA-01.
- Customer inquiry routing results are documented separately in QA-03.

## Testing Summary

| Test | Status |
|---|---|
| Dealership storefront data isolation | PASS — UI level only |
| Vehicle comparison | PASS |
| Dealership selection reset | CONDITIONAL PASS — navigation method requires verification |
| Live AI functionality | NOT TESTED — disabled in offline rehearsal |
| Database-level tenant isolation | NOT TESTED |

## Related Reports

- [QA-01 — Security and Data Isolation Testing](../security-data-isolation-testing.md)
- [QA-03 — Customer Inquiry Routing and Data Isolation](../QA03_Inquiry_Test_GitHub/customer-inquiry-routing-testing.md)

## Evidence

Screenshots are listed in capture order. Browser chrome was cropped from the original captures where applicable; the application content was not altered.

1. [QA02-01-Lakefront-Inventory.png](screenshots/QA02-01-Lakefront-Inventory.png)
2. [QA02-02-Lakefront-Inventory-Continued.png](screenshots/QA02-02-Lakefront-Inventory-Continued.png)
3. [QA02-03-Lakefront-Empty-Comparison.png](screenshots/QA02-03-Lakefront-Empty-Comparison.png)
4. [QA02-04-Offline-AI-Unavailable.png](screenshots/QA02-04-Offline-AI-Unavailable.png)
5. [QA02-05-Lakefront-FAQ.png](screenshots/QA02-05-Lakefront-FAQ.png)
6. [QA02-06-Ridgeway-Inventory.png](screenshots/QA02-06-Ridgeway-Inventory.png)
7. [QA02-07-Ridgeway-Inventory-Continued.png](screenshots/QA02-07-Ridgeway-Inventory-Continued.png)
8. [QA02-08-Ridgeway-Empty-Comparison-Baseline.png](screenshots/QA02-08-Ridgeway-Empty-Comparison-Baseline.png)
9. [QA02-09-Ridgeway-FAQ.png](screenshots/QA02-09-Ridgeway-FAQ.png)
10. [QA02-10-Lakefront-Vehicles-Selected.png](screenshots/QA02-10-Lakefront-Vehicles-Selected.png)
11. [QA02-11-Lakefront-Comparison.png](screenshots/QA02-11-Lakefront-Comparison.png)
12. [QA02-12-Lakefront-Specifications.png](screenshots/QA02-12-Lakefront-Specifications.png)
13. [QA02-13-Lakefront-Price-Difference.png](screenshots/QA02-13-Lakefront-Price-Difference.png)
14. [QA02-14-Ridgeway-Inventory-After-Switch.png](screenshots/QA02-14-Ridgeway-Inventory-After-Switch.png)
15. [QA02-15-Ridgeway-Comparison-After-Switch.png](screenshots/QA02-15-Ridgeway-Comparison-After-Switch.png)
16. [QA02-16-Ridgeway-Comparison.png](screenshots/QA02-16-Ridgeway-Comparison.png)
17. [QA02-17-Ridgeway-Specifications.png](screenshots/QA02-17-Ridgeway-Specifications.png)
18. [QA02-18-Ridgeway-Price-Difference.png](screenshots/QA02-18-Ridgeway-Price-Difference.png)

## Conclusion

Storefront-level dealership separation and non-AI vehicle comparison functionality passed the documented manual testing scenarios.

The dealership selection reset received a conditional pass because the navigation method requires additional verification.

These results are limited to the offline rehearsal environment and do not establish comprehensive database security or production readiness.
