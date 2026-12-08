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

PASSED — Initial publication workflow.

Testing subsequent private edits to previously published information remains pending.

### Security Observation

No premature disclosure of private information was observed through the public FAQ interface.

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
| Offline rehearsal setup | Successful |
| Simulated owner authentication | Successful |
| Private knowledge saving | Passed |
| Unpublished information protection | Passed |
| Initial public publication | Passed |
| Subsequent private edit | Pending |
| Dealership data isolation | Pending |
| Vehicle comparison | Pending |
| Customer inquiry integration | Pending |

## 6. Testing Restrictions

- No production database modifications.
- No source code modifications.
- No paid AI requests.
- No production credential changes.
- Testing limited to the approved offline rehearsal environment.

## 7. Conclusion

The initial publication test successfully demonstrated that privately saved business information remained hidden from the public storefront until publication.

This provides application-level evidence of private and public information separation.

Additional testing is required to verify subsequent private edits, dealership selection isolation and customer inquiry routing.

These results do not establish comprehensive database security or production readiness.