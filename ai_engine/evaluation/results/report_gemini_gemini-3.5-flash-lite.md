# BriefReady evaluation report

- Run: 2026-12-20 22:10
- Provider / model: gemini / gemini-3.5-flash-lite
- Cases run: 15 succeeded, 0 failed

**Read this first.** The gold labels are a small hand-made set (draft labels, to be reviewed by the team). Matching is lenient and span-based (50% overlap of the shorter evidence span). Precision is pessimistic when the gold set is incomplete. Question coverage is a proxy for relevance; use the manual review sheet below for real relevance judgements. With this few cases the numbers are indicative only.

## Aggregate metrics (micro-averaged)

| Metric | Value |
|---|---|
| Requirement precision | 0.980 |
| Requirement recall | 0.979 |
| Requirement F1 | 0.979 |
| Classification accuracy (confirmed vs unclear, on recalled items) | 0.939 |
| Evidence validity rate | 1.000 |
| Unsupported requirement rate | 0.000 |
| Contradiction precision | 0.600 |
| Contradiction recall | 0.750 |
| Contradiction F1 | 0.667 |
| Missing-information recall (keyword groups) | 0.655 |
| Question coverage of found issues | 0.912 |
| Average questions per case | 4.267 |

## Per case

| Case | Scenario | Req P (matched/pred) | Req R (recalled/gold) | Class. (ok/total) | Contra (gold/pred/matched) | Missing (recalled/gold) | Questions | Warnings |
|---|---|---|---|---|---|---|---|---|
| case01 | very_vague | 3/3 | 2/2 | 2/2 | 0/0/0 | 4/4 | 5 | 0 |
| case02 | highly_detailed | 13/13 | 13/13 | 13/13 | 0/0/0 | 0/2 | 2 | 1 |
| case03 | missing_deadline | 7/7 | 6/6 | 6/6 | 0/0/0 | 4/4 | 4 | 0 |
| case04 | ambiguous_deadline | 5/5 | 5/5 | 5/5 | 0/0/0 | 2/3 | 4 | 1 |
| case05 | contradictory | 7/7 | 7/7 | 7/7 | 2/3/1 | 2/3 | 5 | 1 |
| case06 | no_functional | 2/3 | 2/2 | 1/2 | 0/0/0 | 3/4 | 3 | 1 |
| case07 | technical_constraints | 7/7 | 6/6 | 6/6 | 0/0/0 | 1/3 | 2 | 1 |
| case08 | multiple_deliverables | 6/6 | 6/6 | 5/5 | 0/0/0 | 4/4 | 4 | 1 |
| case09 | unclear_responsibilities | 6/6 | 4/4 | 2/4 | 0/0/0 | 2/4 | 4 | 2 |
| case10 | explicit_budget | 6/6 | 7/7 | 7/7 | 0/0/0 | 2/4 | 3 | 1 |
| case11 | security | 5/5 | 5/5 | 5/5 | 0/0/0 | 2/4 | 4 | 1 |
| case12 | non_functional | 6/6 | 4/5 | 4/4 | 0/0/0 | 3/4 | 7 | 0 |
| case13 | very_short | 1/1 | 1/1 | 0/1 | 0/0/0 | 2/4 | 2 | 0 |
| case14 | very_long | 21/22 | 19/20 | 12/13 | 1/1/1 | 3/4 | 11 | 1 |
| case15 | unusual_terminology | 4/4 | 5/5 | 2/2 | 1/1/1 | 2/4 | 4 | 0 |

## Manual review sheet

Tick the questions that are relevant and non-redundant. Check unmatched predictions: they are either engine errors or gaps in the gold labels.

### case01 (very_vague)

- [ ] Q1 [HIGH] What is the primary purpose and industry of your business?
- [ ] Q3 [HIGH] What key features or functionality should the website include?
- [ ] Q4 [HIGH] Do you have a target deadline for launching the website?
- [ ] Q5 [HIGH] What is your budget for this project?
- [ ] Q2 [MEDIUM] What specific design style or aesthetic do you envision for the website?

### case02 (highly_detailed)

- [ ] Q1 [HIGH] Which specific AWS services should be used for deployment in the ap-south-1 region?
- [ ] Q2 [MEDIUM] What is the specific Google Workspace domain name for staff logins?

### case03 (missing_deadline)

- [ ] Q1 [HIGH] Which payment gateway or provider should be used for processing membership payments?
- [ ] Q2 [HIGH] Does the gym currently use any management software or database that the mobile app needs to integrate with?
- [ ] Q3 [MEDIUM] What is your target launch timeline for the mobile app?
- [ ] Q4 [MEDIUM] Do you have a defined budget range for this project?

### case04 (ambiguous_deadline)

- [ ] Q1 [HIGH] What is your target delivery date?
- [ ] Q2 [HIGH] Which email service provider should the signup box connect to?
- [ ] Q3 [HIGH] Where should contact form submissions be sent?
- [ ] Q4 [MEDIUM] Is there a firm deadline for the launch?

### case05 (contradictory)

- [ ] Q1 [HIGH] Which mobile operating systems should the game support?
- [ ] Q2 [HIGH] What is the game genre and core gameplay style?
- [ ] Q3 [HIGH] How can the 10-day deadline be reconciled with the large scope of 50 3D levels and 100-player multiplayer?
- [ ] Q4 [HIGH] Does the offline play requirement apply only to single-player mode, while multiplayer requires internet?
- [ ] Q5 [MEDIUM] How will ongoing server hosting and backend costs be covered given the 500 dollar budget?
- unmatched contradiction: C2 (definite): play without any internet connection | multiplayer for up to 100 players
- unmatched contradiction: C3 (potential): total budget is 500 dollars | synced in real time to a central server

### case06 (no_functional)

- [ ] Q1 [HIGH] What specific deliverables or changes do you expect to improve your online presence?
- [ ] Q2 [HIGH] What is your target completion date?
- [ ] Q3 [HIGH] What is your budget for this project?
- unmatched requirement: R2 [confirmed] Our competitors seem to be doing better online and we feel left behind

### case07 (technical_constraints)

- [ ] Q2 [HIGH] Where is the current source code repository and how can we get access to the codebase and test suite?
- [ ] Q1 [MEDIUM] When do you need the migration to be completed?

### case08 (multiple_deliverables)

- [ ] Q1 [HIGH] What is the target completion date or deadline for the marketing website?
- [ ] Q2 [HIGH] What is the overall project budget?
- [ ] Q3 [HIGH] What specific features and user flows should be included in the iOS and Android apps?
- [ ] Q4 [MEDIUM] Are there any preferred technologies or hosting providers for this project?

### case09 (unclear_responsibilities)

- [ ] Q1 [HIGH] Will you be using your current hosting environment, or do we need to set up new hosting?
- [ ] Q2 [HIGH] Which payment gateway should be integrated into the shop?
- [ ] Q3 [MEDIUM] What is your target launch date for the website?
- [ ] Q4 [MEDIUM] What platform or specific features do you need for the shop?

### case10 (explicit_budget)

- [ ] Q2 [HIGH] Where should the website be hosted, and do you already have a domain name?
- [ ] Q3 [HIGH] How should class schedules, recurring classes, and instructor profiles be managed in the booking system?
- [ ] Q1 [MEDIUM] What specific features or design elements do you consider essential versus out of scope for a 'simple' website?

### case11 (security)

- [ ] Q1 [HIGH] What specific features should the patient appointment portal include?
- [ ] Q2 [HIGH] Will the portal be a web application, a mobile application, or both?
- [ ] Q3 [MEDIUM] What is the target deadline for launching the portal?
- [ ] Q4 [MEDIUM] What is the allocated budget for this project?

### case12 (non_functional)

- [ ] Q1 [HIGH] What is the maximum acceptable load time in seconds for generating a report with 10,000 rows?
- [ ] Q2 [HIGH] What specific security standards or compliance regulations must the tool meet?
- [ ] Q3 [HIGH] What data sources will the reporting tool need to connect to?
- [ ] Q4 [HIGH] What is your target budget and deadline for this project?
- [ ] Q5 [HIGH] What hosting environment or cloud provider do you prefer for achieving the 99.9% uptime?
- [ ] Q6 [MEDIUM] Are there any specific UI/UX guidelines or design systems we should follow to ensure ease of use?
- [ ] Q7 [MEDIUM] What is the expected increase in user concurrency and data volume over the next 2-3 years?

### case13 (very_short)

- [ ] Q1 [HIGH] What is the main purpose and core functionality of the app?
- [ ] Q2 [HIGH] Which platforms should the app be built for (e.g., iOS, Android, Web)?

### case14 (very_long)

- [ ] Q1 [HIGH] Do you prefer the ordering system integrated directly into your existing WordPress site or hosted as a separate application on its own domain?
- [ ] Q2 [HIGH] Which payment gateway provider would you like to use for UPI and credit card transactions?
- [ ] Q3 [HIGH] Which SMS gateway provider should be used for sending order-ready notifications?
- [ ] Q4 [MEDIUM] How many points should customers earn per order, and what are the rules for redeeming them in the loyalty programme?
- [ ] Q5 [MEDIUM] What specific tablet models or operating systems are the bakery managers using for order management?
- [ ] Q6 [MEDIUM] What specific design elements or color palettes should be used to match your warm brand?
- [ ] Q7 [MEDIUM] Are there specific accessibility standards or font sizes required for older users?
- [ ] Q8 [MEDIUM] What specific security standards or certifications must the payment processing meet?
- [ ] Q9 [MEDIUM] What is the maximum acceptable page load time on slow mobile networks?
- [ ] Q10 [MEDIUM] How many additional bakeries do you plan to open next year, and what traffic increase do you anticipate?
- [ ] Q11 [MEDIUM] Should we design the database structure now to easily support an admin panel in the future?
- unmatched requirement: R22 [unclear] we might want one later

### case15 (unusual_terminology)

- [ ] Q1 [HIGH] What specific elements of the dashboard should be interactive, and what parts should remain static?
- [ ] Q2 [HIGH] What data source should the dashboard connect to in order to update daily?
- [ ] Q4 [HIGH] Could you specify: Target platforms and technologies?
- [ ] Q3 [MEDIUM] Which spreadsheet file format do you prefer for the download feature (e.g., CSV, Excel)?
