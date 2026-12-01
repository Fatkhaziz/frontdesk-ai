# Course document coverage

Checked against the authenticated CIS 457 Blackboard course on December 1, 2026. The items below identify available artifacts and specific remaining review work. A repository upload is not a course submission.

## Final submissions

| Blackboard item | Due date Eastern | Current artifact | Required final check |
| --- | --- | --- | --- |
| Team Project Report | December 11, 2026, 11:59 p.m. | [Word report](FrontDesk_AI_Team_Project_Report.docx), [PDF](FrontDesk_AI_Team_Project_Report.pdf) | Update live acceptance from actual results, complete team review and confirm faculty collaborator access. |
| End of Semester Team Presentation | December 11, 2026, 11:59 p.m. | [Slide PDF file](FrontDesk_AI_End_of_Semester_Presentation.pdf), [speaking notes](presentation-notes.md) | Submit a file copy, rehearse 20 minutes plus 5 minutes Q&A, confirm the assigned December 11 or 17 session and have every member present actual work. |
| Individual Ethics, Project Reflection and Team Member Assessment | December 12, 2026, 11:59 p.m. | Private individual document retained outside this public repository | Include actual December observations before finalizing the whole-semester assessment. The ethics, four reflection responses and rubric-based assessment belong in one private individual submission. |

### Team report coverage

| Required theme | Report location |
| --- | --- |
| Introduction, vision, problems, impacts and current workarounds | Sections 1 and 1.1–1.2 |
| Actual stakeholders and elicitation | Section 2, with named recorded stakeholder and faculty feedback |
| Empathy map, persona, pains and implications | Section 2.1 and the separate empathy artifact |
| Complete final scope and functional requirements | Section 3, FR-01–FR-26 |
| Brief use cases and complex fully developed use cases | Sections 3.8–3.11, including UC-19/UC-20 additions |
| Measurable usability, efficiency and security/privacy targets | Section 3.7 and clarified fall targets |
| Standards, frameworks, URLs, application and constraints | Section 4 and references |
| Architecture, context, DFD and data model | Section 5, figures 1–5 and schema table |
| UI flow and chosen technology justifications | Section 6 and figure 6 |
| Threat-model diagram, STRIDE, CIA impact and mitigations | Section 7 and figure 7 |
| Alternative designs | Section 8 |
| Implemented services and evidence | Section 3.12, Section 9 and Current release implementation |
| Completion releases and responsibilities | Sections 9–10 |
| Applied principles and previous coursework | Section 10 |
| GitHub and development practices | Sections 9 and 9.1 |

The requirement for complex-use-case work by each individual member cannot be satisfied by assigning authorship after the fact. The report records the known joint design work and proposed review responsibilities. Each member should supply any missing actual artifact or substantive review before final submission.

## Earlier assignments and team records

| Blackboard item | Available document and status |
| --- | --- |
| Team Charter and Team Member Assessment Rubrics with Grading Scale | Shared original [rubric](history/Team_Evaluation_Rubric.docx) plus a [current proposed charter](FrontDesk_AI_Team_Charter.docx). Blackboard feedback states the earlier submission lacked a charter. Team adoption of the new charter remains to be recorded. The signed mentor agreement mentioned in feedback was not available for retrieval in this task. |
| Project Market Research and Competitive Analysis | [Current sourced analysis](FrontDesk_AI_Market_Research_and_Competitive_Analysis.docx). The September original is unavailable in the accessible files and Blackboard content. This document does not claim to reproduce that original. |
| Customer empathy map | [Current interpretation](FrontDesk_AI_Empathy_Map_and_Interpretation.docx) and [original board image](history/Empathy_Map_Original.png). |
| Requirements, Use Cases and Constraints | [Current specification](FrontDesk_AI_Requirements_Use_Cases_and_Constraints.docx), preserving expanded faculty requirements and final-system plans. |
| Initial System Design | [Original](history/AI_Receptionist_Initial_System_Design.docx), superseded for current implementation by [design version 7](FrontDesk_AI_Detailed_System_Design_v7.docx). |
| Detailed System Design | [Current design version 7](FrontDesk_AI_Detailed_System_Design_v7.docx), with original and superseded copies retained as history. |
| Technical feasibility demo | [Original presentation](history/FrontDesk_AI_Feasibility_Demo_Presentation_Final_v2.pptx) and subsequent code history. |
| September team and mentor minutes | [Dated original](history/September_Team_and_Mentor_Meeting_Minutes.docx), preserved without adding later work to earlier meetings. |
| October team and mentor minutes | [Dated original](history/October_Team_and_Mentor_Meeting_Minutes.docx), preserved without inventing meeting times or mentor attendance. |
| September and October individual assessments | Private individual submissions; excluded from the public team repository. |

## Verification boundary

The current code baseline is [main a38131d](https://github.com/Fatkhaziz/frontdesk-ai/commit/a38131df421c0bc0db21463a5ac22387a4efa03c). [CI run 45940859405](https://github.com/Fatkhaziz/frontdesk-ai/actions/runs/45940859405) passed 97 backend and 13 frontend tests, production build, isolated PostgreSQL upgrades and three rendered browser workflows. Those application checks simulate Auth and Grok.

Earlier real owner-question and provider completions exist in the supplied evidence. Later shopping requests were rejected by application validation. This document update does not execute or certify a new real conversation. The latest first turn and follow-up must be checked in the configured Mac environment before presenting that version as live verified.
