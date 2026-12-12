
# QA-02 — Dealership Data Isolation and Vehicle Comparison

**Author:** Amar Al Balkhi  
**Release:** Fall Release 1  
**Initial Testing Date:** December 8, 2026  
**Retest Date:** December 9, 2026  
**Initial Application Version:** `c8f74d4829abd062f6e3f15f77d2179f6ca2225c` (recorded during initial setup; not independently rechecked during the initial QA-02 test)  
**Retest GitHub Commit:** `181c2ea7115f05805027b57b452f36a391309946`  
**Environment:** Windows, Google Chrome, local offline rehearsal, port 8002

## 1. Objective

Verify storefront-level separation of inventory and FAQs, vehicle comparison accuracy, and automatic selection reset when navigating between dealerships.

## 2. Initial Testing — December 8, 2026

| Step | Expected result | Actual result | Status |
|---|---|---|---|
| Open Lakefront Motors inventory and FAQs | Only its own listings and FAQs appear | Five sample listings and the test-drive FAQ appeared | PASS — UI level only |
| Open Ridgeway Auto inventory and FAQs | Separate inventory and FAQ | Chevrolet Bolt EV and Kia Telluride, with a different FAQ | PASS — UI level only |
| Open Compare without selecting vehicles | Comparison requires at least two vehicles | Both storefronts displayed the minimum-selection prompt | PASS |
| Select Honda Accord and Toyota Camry at Lakefront and open Compare | Two selected vehicles and accurate published facts | Both displayed at $23,500 and 42,000 miles; price difference $0.00 | PASS |
| Navigate from Lakefront to Ridgeway | Previous vehicle selections reset | Ridgeway displayed an empty comparison | CONDITIONAL PASS during initial testing |
| Select Chevrolet Bolt EV and Kia Telluride at Ridgeway | Only Ridgeway selections and accurate price difference | Vehicles displayed at $21,800 and $28,400; price difference $6,600 | PASS |
| Review unspecified vehicle attributes | Missing fields labeled rather than invented | Multiple fields displayed Not provided | PASS |

The initial dealership selection-reset result was conditionally passed because the navigation method required additional verification.

## 3. Retesting — December 9, 2026

Following the review feedback, the dealership selection-reset test was repeated in the offline rehearsal environment.

The repository commit hash was recorded before starting the rehearsal.

The objective of the retest was to verify selection reset in both directions during normal storefront navigation without manually clearing selections, refreshing the browser, or opening a new browser tab.

### Retest Procedures

1. Opened the Lakefront Motors customer storefront.
2. Opened the published inventory.
3. Selected the 2022 Honda Accord Hybrid EX-L and 2022 Toyota Camry.
4. Opened the comparison interface.
5. Verified that both vehicles displayed the expected prices and mileage.
6. Confirmed that the listed price difference was $0.00.
7. Navigated through All dealerships to Ridgeway Auto without manually clearing the previous selections.
8. Opened the Ridgeway comparison interface without selecting vehicles.
9. Confirmed that the comparison was empty and displayed the message: Choose at least two vehicles.
10. Selected the 2023 Chevrolet Bolt EV 1LT and 2022 Kia Telluride SX AWD at Ridgeway Auto.
11. Opened the comparison interface and verified the displayed vehicles and prices.
12. Confirmed that the listed price difference was $6,600.
13. Navigated through All dealerships back to Lakefront Motors without manually clearing the Ridgeway selections.
14. Opened the Lakefront comparison interface without selecting additional vehicles.
15. Confirmed that the comparison was empty and displayed the minimum-selection prompt.

### Expected and Actual Results

| Verification | Expected Result | Actual Result | Status |
|---|---|---|---|
| Lakefront vehicle selection | Only selected Lakefront vehicles appear | Honda Accord and Toyota Camry selected | PASS |
| Lakefront comparison | Accurate displayed prices and mileage | Both vehicles displayed at $23,500 and 42,000 miles | PASS |
| Lakefront price difference | $0.00 | $0.00 displayed | PASS |
| Lakefront to Ridgeway selection reset | Previous selections do not carry over | Ridgeway comparison was empty | PASS |
| Ridgeway vehicle selection | Only selected Ridgeway vehicles appear | Chevrolet Bolt EV and Kia Telluride selected | PASS |
| Ridgeway comparison | Expected vehicle prices displayed | $21,800 and $28,400 displayed | PASS |
| Ridgeway price difference | $6,600 | $6,600 displayed | PASS |
| Ridgeway to Lakefront selection reset | Previous selections do not carry over | Lakefront comparison was empty | PASS |
| Missing vehicle specifications | Unspecified fields are labeled | Not provided displayed | PASS |

## 4. Vehicle Comparison Results

### Lakefront Motors

| Vehicle | Price | Mileage |
|---|---:|---:|
| 2022 Honda Accord Hybrid EX-L | $23,500 | 42,000 |
| 2022 Toyota Camry | $23,500 | 42,000 |

Expected price difference: $0.00.

Actual price difference: $0.00.

### Ridgeway Auto

| Vehicle | Price |
|---|---:|
| 2023 Chevrolet Bolt EV 1LT | $21,800 |
| 2022 Kia Telluride SX AWD | $28,400 |

Expected price difference: $6,600.

Actual price difference: $6,600.

## 5. Selection Reset Verification

The selection-reset workflow was tested in both directions:

- Lakefront Motors to Ridgeway Auto.
- Ridgeway Auto to Lakefront Motors.

In both scenarios, the destination dealership displayed an empty comparison interface with the message: Choose at least two vehicles.

No vehicles from the previous dealership appeared in the destination comparison interface.

The previously conditional selection-reset result is now marked PASSED for the tested navigation workflow.

## 6. Blockers and Resolution

During the December 9 rehearsal startup, Windows error 10048 occurred because port 8002 was already occupied by an existing rehearsal process.

The existing process was identified, and the rehearsal environment was subsequently restarted successfully.

No remaining functional blockers prevented completion of the non-AI vehicle comparison and selection-reset retests.

## 7. Additional Observations and Limitations

- AI chat was unavailable in the offline rehearsal, as expected.
- AI explanation buttons were disabled; live AI behavior was not tested.
- Vehicle comparison results were evaluated using synthetic published vehicle information.
- No cross-dealership vehicle selections were observed in the tested comparison interfaces.
- Screenshot evidence supports application interface behavior, not database-level tenant isolation.
- Production authentication, database permissions and live database security were not independently verified.
- No application source code modifications or paid AI requests were required.
- Subsequent private-edit verification was successfully completed on December 9 under QA-01.
- Customer inquiry routing results are documented separately under QA-03.

## 8. Final Testing Summary

| Test | Final Status |
|---|---|
| Dealership storefront data isolation | PASS — UI level only |
| Lakefront vehicle comparison | PASS |
| Ridgeway vehicle comparison | PASS |
| Vehicle price difference calculations | PASS |
| Lakefront to Ridgeway selection reset | PASS — December 9 |
| Ridgeway to Lakefront selection reset | PASS — December 9 |
| Subsequent private-edit verification | PASS — documented in QA-01 |
| Customer inquiry routing | Previously passed — documented in QA-03 |
| Live AI functionality | NOT TESTED — disabled in offline rehearsal |
| Database-level tenant isolation | NOT TESTED |

## 9. Related Reports

- [QA-01 — Security and Data Isolation Testing](../security-data-isolation-testing.md)
- [QA-03 — Customer Inquiry Routing and Data Isolation](../QA03_Inquiry_Test_GitHub/customer-inquiry-routing-testing.md)

## 10. Initial Testing Evidence — December 8

Original screenshots are retained to preserve the initial testing history.

Browser chrome was cropped from the original captures where applicable; the application content was not altered.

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

## 11. Retest Evidence — December 9

1. [Lakefront vehicle selection](screenshots/QA02-Retest-01-Lakefront-Selection.png)
2. [Lakefront vehicle comparison](screenshots/QA02-Retest-02-Lakefront-Comparison.png)
3. [Lakefront comparison details and price difference](screenshots/QA02-Retest-03-Lakefront-Comparison-Details.png)
4. [Ridgeway empty comparison after switching from Lakefront](screenshots/QA02-Retest-04-Ridgeway-Selection-Reset.png)
5. [Ridgeway vehicle comparison](screenshots/QA02-Retest-05-Ridgeway-Comparison.png)
6. [Ridgeway comparison details and price difference](screenshots/QA02-Retest-06-Ridgeway-Comparison-Details.png)
7. [Lakefront empty comparison after switching from Ridgeway](screenshots/QA02-Retest-07-Lakefront-Selection-Reset.png)

## 12. Conclusion

Storefront-level dealership separation and non-AI vehicle comparison functionality passed the documented manual testing scenarios.

The December 9 retest successfully completed the previously conditional dealership selection-reset verification.

The comparison interface displayed the expected vehicles and price differences at both dealerships. Vehicle selections did not carry over when navigating between Lakefront Motors and Ridgeway Auto in either direction during the tested workflow.

The final QA-02 result is PASSED within the tested offline interface scope.

These results provide application-level evidence of dealership separation and vehicle comparison functionality. They do not establish comprehensive database security, production authentication security or production readiness.
