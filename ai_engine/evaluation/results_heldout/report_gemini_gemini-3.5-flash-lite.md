# BriefReady evaluation report

- Run: 2026-12-20 22:21
- Provider / model: gemini / gemini-3.5-flash-lite
- Cases run: 5 succeeded, 0 failed

**Read this first.** The gold labels are a small hand-made set (draft labels, to be reviewed by the team). Matching is lenient and span-based (50% overlap of the shorter evidence span). Precision is pessimistic when the gold set is incomplete. Question coverage is a proxy for relevance; use the manual review sheet below for real relevance judgements. With this few cases the numbers are indicative only.

## Aggregate metrics (micro-averaged)

| Metric | Value |
|---|---|
| Requirement precision | 1.000 |
| Requirement recall | 0.946 |
| Requirement F1 | 0.972 |
| Classification accuracy (confirmed vs unclear, on recalled items) | 0.967 |
| Evidence validity rate | 1.000 |
| Unsupported requirement rate | 0.000 |
| Contradiction precision | 0.667 |
| Contradiction recall | 0.667 |
| Contradiction F1 | 0.667 |
| Missing-information recall (keyword groups) | 0.500 |
| Question coverage of found issues | 0.810 |
| Average questions per case | 4.000 |

## Per case

| Case | Scenario | Req P (matched/pred) | Req R (recalled/gold) | Class. (ok/total) | Contra (gold/pred/matched) | Missing (recalled/gold) | Questions | Warnings |
|---|---|---|---|---|---|---|---|---|
| h01 | hedged_no_contradiction | 6/6 | 6/8 | 5/5 | 0/1/0 | 2/4 | 6 | 0 |
| h02 | logical_contradictions | 7/7 | 5/5 | 1/1 | 2/1/1 | 2/4 | 3 | 1 |
| h03 | hedging_and_vague_responsibility | 7/7 | 6/6 | 5/6 | 0/0/0 | 2/4 | 3 | 1 |
| h04 | privacy_vs_multidevice | 7/7 | 7/7 | 7/7 | 1/1/1 | 1/4 | 4 | 1 |
| h05 | realistic_ngo_website | 12/12 | 11/11 | 11/11 | 0/0/0 | 3/4 | 4 | 1 |

## Manual review sheet

Tick the questions that are relevant and non-redundant. Check unmatched predictions: they are either engine errors or gaps in the gold labels.

### h01 (hedged_no_contradiction)

- [ ] Q1 [HIGH] What are your restaurant opening hours and total table capacity?
- [ ] Q2 [HIGH] Where should the reservation system be hosted?
- [ ] Q3 [MEDIUM] Do you need SMS reminders included for the launch next Friday?
- [ ] Q4 [MEDIUM] What is your maximum budget for this project?
- [ ] Q5 [MEDIUM] What specific features or views do your staff need in the booking management interface?
- [ ] Q6 [MEDIUM] Confirm if next Friday is a hard deadline and if scope can be reduced to meet it.
- unmatched contradiction: C1 (potential): Please build it by next Friday | Customers should pick a date, time and party size, and get a confirmation email. We might add SMS reminders later. It has to be really simple for staff to manage bookings.

### h02 (logical_contradictions)

- [ ] Q1 [HIGH] How can personal profile pages exist and membership be restricted if there are no user accounts and no login requirement?
- [ ] Q2 [HIGH] What specific information or fields should be displayed on each member's personal profile page?
- [ ] Q3 [MEDIUM] How is membership enforced if there are no user accounts and anyone can browse without logging in?

### h03 (hedging_and_vague_responsibility)

- [ ] Q1 [HIGH] What file format should the summary report be generated in?
- [ ] Q2 [HIGH] What is the column structure of the input sales CSV files?
- [ ] Q3 [MEDIUM] Is the email report feature required, and if so, what are the SMTP settings and recipient addresses?

### h04 (privacy_vs_multidevice)

- [ ] Q1 [HIGH] Which operating systems and device types should the app support?
- [ ] Q2 [HIGH] How should data be synchronized across multiple devices without using a central server?
- [ ] Q4 [MEDIUM] Are there specific performance benchmarks or maximum load times the app should meet?
- [ ] Q3 [LOW] What visual styles or design references do you consider elegant?

### h05 (realistic_ngo_website)

- [ ] Q1 [HIGH] Which payment gateway would you like to use for processing UPI donations?
- [ ] Q2 [HIGH] What legal registration details and numbering format should be included on the automated tax receipts?
- [ ] Q3 [MEDIUM] What content management system or update interface would best suit your non-technical team?
- [ ] Q4 [MEDIUM] Are there specific security standards or data privacy regulations you need the donor system to comply with?
