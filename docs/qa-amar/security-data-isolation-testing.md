
# FrontDesk AI — Security and Data Isolation Testing

**Author:** Amar Al Balkhi  
**Release:** Fall Release 1  
**Initial Testing Date:** December 8, 2026  
**Retest Date:** December 9, 2026  
**Initial Application Version:** c8f74d4829abd062f6e3f15f77d2179f6ca2225c  
**Retest GitHub Commit:** 181c2ea7115f05805027b57b452f36a391309946  
**Environment:** Local Offline Rehearsal  
**Operating System:** Windows  
**Browser:** Google Chrome  
**Port:** 8002

## 1. Testing Objective

The objective of this testing process is to verify that private business information remains hidden from the customer storefront until explicitly published and to evaluate data isolation between dealerships at the application interface level.

## 2. Testing Environment

The FrontDesk AI repository was cloned from GitHub and configured locally using Python 3.12.10, Node.js and the required project dependencies.

The offline rehearsal environment was launched from the repository directory using the following Windows PowerShell command:

```powershell
.\.venv\Scripts\python.exe -m scripts.rehearse
```

The environment uses synthetic data, simulated authentication and a temporary database.

No production database access or paid AI requests were required.

## 3. QA-01 — Private/Public Information Separation

### Initial Testing — December 8, 2026

1. Signed in as the Lakefront Motors owner.
2. Opened the Owner Knowledge section.
3. Verified that no questions were initially published.
4. Created a new test question: Are test drives available?
5. Entered the answer: Test drives are available by appointment. QA verification 001.
6. Added a synthetic testing source reference.
7. Approved the answer and saved it privately.
8. Verified that the private revision increased while the published revision remained none.
9. Refreshed the customer storefront.
10. Confirmed that the privately saved question remained hidden.
11. Published the approved owner knowledge.
12. Verified that the question, answer and source reference appeared on the customer storefront.

### Initial Result

PASSED — Initial publication workflow.

The subsequent private-edit verification remained incomplete during the initial testing session.

### Retesting — December 9, 2026

Following the review feedback, the previously incomplete subsequent private-edit check was performed again.

### Retest Procedures

1. Updated the local repository and recorded the current GitHub commit hash.
2. Started the offline rehearsal environment on port 8002.
3. Signed in using the Lakefront Motors rehearsal owner account.
4. Created and approved the test question and original answer.
5. Published the original answer.
6. Confirmed that private revision 2 and published revision 2 were displayed.
7. Opened the public FAQ page and verified that QA verification 001 was visible.
8. Modified the owner-provided answer to: Test drives are available Monday through Friday by appointment. QA verification 002.
9. Saved the updated answer privately without publishing.
10. Confirmed that the private revision increased to 3 while the published revision remained 2.
11. Refreshed the customer storefront and confirmed that QA verification 001 remained publicly visible.
12. Verified that QA verification 002 was not displayed on the public FAQ page.
13. Approved and republished the updated answer.
14. Confirmed that both private and published revisions increased to 4.
15. Verified that the public storefront displayed QA verification 002 after republication.

### Expected and Actual Results

| Verification | Expected Result | Actual Result | Status |
|---|---|---|---|
| Original publication | Original answer visible publicly | QA verification 001 displayed | Passed |
| Subsequent private edit | Updated private revision | Private revision 3 | Passed |
| Published revision protection | Published revision remains unchanged | Published revision 2 | Passed |
| Public information separation | Original answer remains visible | QA verification 001 displayed | Passed |
| Updated answer confidentiality | Updated answer remains hidden | QA verification 002 not displayed | Passed |
| Republication | Private and published revisions synchronized | Both revisions increased to 4 | Passed |
| Updated public answer | Updated answer visible after publication | QA verification 002 displayed | Passed |

### Final QA-01 Status

PASSED — Initial publication and subsequent private-edit verification at the interface level in the offline rehearsal environment.

### Security Observation

The public FAQ interface continued displaying the previously published answer while a newer private revision existed.

The updated answer became publicly visible only after approval and republication.

No premature disclosure of the updated answer was observed through the tested public FAQ interface.

### Blockers and Resolution

During the December 9 retest, the initial rehearsal startup encountered Windows error 10048 because port 8002 was already occupied by an existing rehearsal process.

The existing process was identified and was no longer running when checked for termination. The rehearsal environment was subsequently restarted successfully on port 8002.

The rehearsal owner account was successfully accessed using the test credentials printed by the application.

No remaining blockers prevented completion of the QA-01 retest.

### Retest Evidence

1. [Original published answer](screenshots/QA01-Retest-01-Original-Published.png)
2. [Saved private edit and revision separation](screenshots/QA01-Retest-02-Private-Edit.png)
3. [Public answer unchanged before republication](screenshots/QA01-Retest-03-Public-Unchanged.png)
4. [Successful republication and synchronized revisions](screenshots/QA01-Retest-04-Republished-Revision.png)
5. [Updated public answer after republication](screenshots/QA01-Retest-05-Updated-Public-Answer.png)

Original testing screenshots are also retained in the screenshots folder.

## 4. Dependency Security Observation

During the initial frontend dependency installation, npm reported four vulnerabilities:

- Two low-severity vulnerabilities.
- Two high-severity vulnerabilities.

No automatic dependency fixes were applied. Further investigation is required to determine whether these reported vulnerabilities affect FrontDesk AI.

Dependency vulnerability remediation was outside the scope of these functional retests.

## 5. Testing Summary

| Test | Final Status |
|---|---|
| Offline rehearsal setup | Successful |
| Simulated owner authentication | Successful |
| Private knowledge saving | Passed |
| Unpublished information protection | Passed |
| Initial public publication | Passed |
| Subsequent private-edit verification | Passed on December 9 |
| Updated answer republication | Passed on December 9 |
| Dealership data isolation | Passed within tested interface scope |
| Vehicle comparison | Passed within tested interface scope |
| Dealership selection reset | Passed on December 9 |
| Customer inquiry integration | Previously passed on December 8 |

Additional testing documentation:

- [QA-02 — Dealership Data Isolation and Vehicle Comparison](QA02_Dealership_Test_GitHub/dealership-isolation-testing.md)
- QA-03 — Customer Inquiry Routing and Inbox Isolation, available in the QA03_Inquiry_Test_GitHub directory.

## 6. Testing Restrictions and Limitations

- No production database modifications.
- No application source code modifications.
- No paid AI requests.
- No production credential changes.
- Testing was limited to the approved offline rehearsal environment.
- Synthetic data and simulated authentication were used.
- Results represent observations through the tested application interfaces.
- Live database security, production authentication and database-level permissions were not independently verified.
- AI-generated responses were outside the scope of the offline retesting.

## 7. Conclusion

The initial publication test demonstrated that privately saved business information remained hidden from the public FAQ interface until publication.

The December 9 retest successfully completed the previously incomplete subsequent private-edit verification.

The application retained the original published answer while the updated answer was saved privately. After explicit republication, the updated answer became visible on the customer storefront.

The dealership selection-reset checks were also completed separately under QA-02.

Both previously outstanding testing checks were completed successfully within the offline rehearsal environment.

These results provide interface-level evidence of private/public information separation, dealership selection isolation and application functionality within the tested workflows. They do not establish comprehensive database security or production readiness.
