# 01. Engagement Overview

## The client

A solo attorney practicing family law, probate, guardianship, and estate administration across several State A and State B counties. One attorney, no full-time staff, a growing caseload.

## Starting state

| System | How it was used | Problem |
|---|---|---|
| Legacy cloud case-management platform | Contacts, matters, documents, billing | Expensive for a solo practice, documents hard to get out, no fit with the rest of the stack |
| Phone system (later replaced) | Calls and voicemail | Calls never became records anywhere |
| Cal.com with Stripe | Paid consultation booking | Bookings landed in email only |
| Gmail | Everything else | The real system of record, by accident |
| PDF court forms | Downloaded and filled by hand | Same facts typed into many forms per case |

There was no single place to answer "who are my active clients, what's due this week, and who still owes me paperwork?"

## What the attorney asked for

1. One system of record the attorney could see and own.
2. New clients onboarded without retyping.
3. Court packets generated from what the client already told the attorney.
4. Deadlines the attorney could not miss.
5. A professional client experience: a portal, a welcome video, a handbook.
6. Documentation good enough that the attorney keeps everything if I'm gone.

## Phases

```mermaid
gantt
    title Engagement phases (2026)
    dateFormat  YYYY-MM
    section Discovery
    Workflow audit and gap analysis       :done, 2026-03, 1M
    section Build
    Airtable architecture (2 bases)       :done, 2026-03, 2M
    Legacy data migration                 :done, 2026-04, 1M
    Lifecycle automations                 :done, 2026-04, 2M
    Court-form PDF pipeline (State A, State B)      :done, 2026-04, 2M
    section Client experience
    Portal, welcome video, handbook       :done, 2026-06, 2M
    section Hardening
    Controlled end-to-end audit           :done, 2026-08, 1M
    Document migration reconciliation     :done, 2026-08, 1M
    section Next generation
    Zapier to AI-agent replacement design :done, 2026-10, 1M
```

### Phase 1. Discovery
- Interviewed the attorney and broke a long email of requests into a numbered action list with owners and effort.
- Wrote a workflow review with 19 findings, each with a recommendation and effort estimate (see `samples/workflow-review.pdf`).
- Researched and compared vendors for the AI receptionist, billing, file storage, client portal, and e-signature (see [08-vendor-evaluations.md](08-vendor-evaluations.md)).

### Phase 2. Architecture and migration
- Split the data model into two bases: **Grow** (marketing and intake: leads, consultations, pipeline, referral sources) and **Manage** (cases, contacts, deadlines, documents, trust accounting, court forms).
- Migrated 844 contacts, 31 matters, and billing history from the legacy platform. Later exported 1,064 documents and reconciled them file by file into Google Drive.

### Phase 3. Automation
- About 21 workflows across native Airtable automations and Zapier, covering intake, consultation, onboarding, active case, and closing.
- 8 automations that advance a case's stage when a court date is entered, and generate deadline records from court-rule templates.
- 30 task templates across case phases and filing types.
- A Python service that fills 20 State A and State B court-form PDFs from Airtable records.

### Phase 4. Client experience
- LaunchBay client portal created automatically at retention.
- BHuman personalized welcome video generated at retention and emailed when the render finishes.
- A family-law client handbook and prospective-client booklet as branded flipbooks.
- AI phone receptionist replacing the old phone system's voicemail flow.

### Phase 5. Hardening and audit
- Read-only audit of Zapier run history to classify every failure before touching anything.
- Controlled end-to-end lifecycle test using the same action staff would take, with a controlled inbox owned by me.
- Adversarial tests on the video callback: replays, missing IDs, malformed payloads.
- Client-shareable audit report with a trigger-by-trigger evidence matrix.

### Phase 6. Replace Zapier with an AI operations agent
- Zapier kept failing, and every recent failure traced back to blank or incomplete data passed along without checks.
- Designed an AI agent that does the integration work itself, validates data first, uses a 15-minute safety sweep, and reports to the attorney in plain language.
- Exported and redacted all 32 Zap configurations as the agent's spec, wrote a build specification, and planned a staged cutover.

## Outcomes

| Metric | Value |
|---|---|
| Airtable tables / fields | 46 / about 1,850 |
| Legacy contacts and matters migrated | 844 / 31 |
| Documents exported and reconciled | 1,064 |
| Court-form PDF templates automated | 20 (13 State A, 7 State B) |
| Crossover fields reused across forms | 101 (36 State A, 65 State B) |
| Live Zaps at the time of the agent redesign | 23 on, 9 off or draft |
| Manual steps left between booking and court-ready PDFs | 2, both intentionally human: attorney review and court filing |

## What stayed human on purpose

- Conflict decisions, legal advice, form approval, and court filing.
- Any client email outside a short list of pre-approved templates.
- Deleting client records or files.
- Spending money or changing vendor plans.
