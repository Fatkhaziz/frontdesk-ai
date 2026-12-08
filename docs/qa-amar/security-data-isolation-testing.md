# FrontDesk AI — Security and Data Isolation Testing

**Author:** Amar Al Balkhi  
**Release:** Fall Release 1  
**Testing Date:** December 8, 2026  
**Application Version:** c8f74d4829abd062f6e3f15f77d2179f6ca2225c  
**Environment:** Local Offline Rehearsal  
**Operating System:** Windows  
**Browser:** Google Chrome

## 1. Testing Objective

The objective of this testing process is to verify that private business information remains protected until explicitly published and to evaluate data isolation between dealerships.

## 2. Testing Environment

The FrontDesk AI repository was cloned from GitHub and configured locally using Python 3.12.10, Node.js and the required project dependencies.

The offline rehearsal environment was successfully launched on port 8002 using synthetic data, simulated authentication and a temporary database.

No production database access or paid AI requests were required.

## 3. QA-01 — Private/Public Information Separation

### Testing Steps

1. Signed in as the Lakefront Motors owner.
2. Opened the Owner Knowledge section.
3. Verified that no questions were initially published.
4. Created a new test question: Are test drives available?
5. Entered the answer: Test drives are available by appointment. QA verification 001.
6. Added a synthetic testing source reference.
7. Approved the answer and saved it privately.
8. Verified that the private revision increased to 1 while the published revision remained none.
9. Refreshed the customer storefront.
10. Confirmed that the privately saved question remained hidden.
11. Published the approved owner knowledge.
12. Opened the customer storefront and verified that the correct question, answer and source reference appeared.

### Expected Result

Private business information must remain hidden from customers until explicitly published by the authorized owner.

### Actual Result

The privately saved question was not displayed on the customer storefront before publication. After publication, the question, approved answer and source reference became publicly available.

### Status

PASS — Initial publication workflow only.

NOT TESTED — Subsequent private edits to previously published information.

The complete QA-01 scenario remains partially completed until the subsequent private-edit test is performed.

### Security Observation

No premature disclosure of private information was observed through the public FAQ interface during the initial publication test.

### Blockers

No blockers were encountered during the initial publication test.

### Evidence

Supporting screenshots are provided in the screenshots folder.

## 4. Dependency Security Observation

During frontend dependency installation, npm reported four vulnerabilities:

- Two low-severity vulnerabilities.
- Two high-severity vulnerabilities.

No automatic dependency fixes were applied. Further investigation is required to determine whether these reported vulnerabilities affect FrontDesk AI.

## 5. Testing Summary

| Test | Status |
|---|---|
| Offline rehearsal setup | PASS |
| Simulated owner authentication | PASS |
| Private knowledge saving | PASS |
| Initial unpublished information protection | PASS |
| Initial public publication | PASS |
| Subsequent private edit | NOT TESTED |
| Dealership storefront data isolation | PASS — UI level only |
| Vehicle comparison | PASS |
| Dealership selection reset | CONDITIONAL PASS — navigation method requires verification |
| Customer inquiry routing | PASS — Lakefront Motors |
| Ridgeway inbox isolation | MANUALLY VERIFIED — screenshot evidence requires correction |
| Live AI functionality | NOT TESTED — disabled in offline rehearsal |

### Related Testing Reports

- [QA-02 — Dealership Data Isolation and Vehicle Comparison](QA02_Dealership_Test_GitHub/dealership-isolation-testing.md)
- [QA-03 — Customer Inquiry Routing and Data Isolation](QA03_Inquiry_Test_GitHub/customer-inquiry-routing-testing.md)

The application version was recorded during the initial setup but was not independently rechecked for QA-02 and QA-03.

## 6. Testing Restrictions

- No production database modifications.
- No source code modifications.
- No paid AI requests.
- No production credential changes.
- Testing limited to the local offline rehearsal environment.

## 7. Conclusion

The initial publication test successfully demonstrated that privately saved business information remained hidden from the public storefront until publication.

QA-02 verified storefront-level dealership separation and vehicle comparison functionality. The dealership selection reset received a conditional pass because the navigation method requires additional verification.

QA-03 verified that a synthetic customer inquiry reached the Lakefront Motors inbox and retained the submitted message and contact information. Ridgeway inbox isolation was manually verified by the tester, but its screenshot evidence requires correction.

Subsequent private-edit testing remains incomplete and requires additional testing.

Live AI functionality, direct API authorization, independent staff-role access and production database isolation were not verified.

These results provide application-level evidence from the offline rehearsal environment but do not establish comprehensive database security or production readiness.
