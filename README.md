# Law Practice Operations: From Scattered Tools to an Autonomous Operations Agent

**Builder:** Alex Malebranche, BoyTwigg AI · [boytwigg.ai](https://www.boytwigg.ai) · me@boytwigg.ai
**Engagement:** Solo family-law, probate, and estate practice serving Missouri and Illinois
**Timeline:** March to October 2026
**Stack:** Airtable · Cal.com · Stripe · Zapier · BHuman · LaunchBay · Gmail · Google Drive · Phonely · Reoon · Python (PyMuPDF, Flask) · TypeScript · Tasklet AI agents

> All client, customer, and matter information has been removed. Names, record IDs, base IDs, webhook URLs, phone numbers, email addresses, and pricing tied to the client's accounts are redacted or replaced with placeholders. Code is published as a reference implementation with identifiers swapped for `REDACTED` placeholders.

---

## The short version

A solo attorney was running her practice out of a legacy case-management platform, a phone system, a booking page, and her inbox. Nothing talked to anything else. Every new client meant retyping the same facts into four places, and every court packet meant filling dozens of PDF fields by hand.

Over eight months I:

1. **Audited** her workflows and turned them into a prioritized plan.
2. **Designed** a two-base Airtable system of record (46 tables, about 1,850 fields) covering leads, consultations, cases, deadlines, trust accounting, exhibits, and 13 court-form tables.
3. **Migrated** her legacy data (844 contacts, 31 matters, billing history, and 1,064 documents) into Airtable and Google Drive, with a file-level reconciliation.
4. **Automated** the client lifecycle end to end: paid booking, conflict check, retention, case creation, client portal, personalized welcome video, court-form PDF generation, deadline reminders, and closing.
5. **Audited and hardened** the automations with staff-style tests, adversarial callback tests, and duplicate-prevention checks, then wrote client-shareable audit reports.
6. **Designed the replacement of Zapier with an AI operations agent** after the automation layer kept breaking on bad input data, including a full spec, a zap-by-zap migration map, and a one-workflow-at-a-time cutover plan.

## Why this repo exists

This is a portfolio of how I think and work, with the client's details removed. The tools matter less than the decisions:

- How to make a chain of six external services produce **exactly one** case, one portal, one video, and one email per client, even when triggers fire twice.
- How to tell the difference between "the automation is broken" and "the automation was handed bad data," and why that distinction changed the whole architecture.
- How to test live production workflows without faking results, paying fake invoices, or emailing real clients.
- How to give an AI agent clear authority boundaries so it can act on its own for routine work and stop for a human on anything legal, financial, or client-facing.

## Where to start

| If you want to see... | Read |
|---|---|
| The business problem, scope, and outcomes | [docs/01-engagement-overview.md](docs/01-engagement-overview.md) |
| The architecture and data model | [docs/02-system-architecture.md](docs/02-system-architecture.md) |
| Every workflow, with flowcharts and guards | [docs/03-client-lifecycle-workflows.md](docs/03-client-lifecycle-workflows.md) |
| Decision trees (idempotency, failure triage, approvals, vendor choices) | [docs/04-decision-trees.md](docs/04-decision-trees.md) |
| How I test live systems | [docs/05-testing-and-audit-method.md](docs/05-testing-and-audit-method.md) |
| Root-cause write-ups of real failures | [docs/06-incident-root-cause-analyses.md](docs/06-incident-root-cause-analyses.md) |
| The legacy data and document migration | [docs/07-data-migration.md](docs/07-data-migration.md) |
| How I evaluate vendors | [docs/08-vendor-evaluations.md](docs/08-vendor-evaluations.md) |
| Replacing Zapier with an AI agent | [docs/09-zapier-to-agent-replacement.md](docs/09-zapier-to-agent-replacement.md) |
| The operating principles behind all of it | [docs/10-principles-and-lessons.md](docs/10-principles-and-lessons.md) |
| The agent specification I handed off | [agent-spec/OPERATIONS_AGENT_SPEC.md](agent-spec/OPERATIONS_AGENT_SPEC.md) |
| Code | [code/](code/) |
| Client-facing deliverable samples (redacted PDFs) | [samples/](samples/) |

## Results at a glance

| Area | Before | After |
|---|---|---|
| New client setup | Manual entry into 4 systems | One stage change in Airtable creates the case, portal, Drive folder, and welcome video |
| Conflict checks | From memory | Automatic name match at booking, flagged to the attorney the same day |
| Court packets | Hand-filled PDFs | 20 MO and IL templates, about 4,800 fillable fields, filled from client intake data with 101 crossover fields reused across forms |
| Deadlines | Calendar and memory | Generated from court-rule templates when a case date is set; reminders on 30/14/7/1-day schedules |
| Documents | Locked in a retiring platform | 1,064 files exported, reconciled, and filed under one central Drive archive linked from each case |
| Reliability | Automations failed silently on blank data | Validation gates, duplicate guards, audit reports, and a design for an agent that checks data before acting |

## Repository layout

```
├── README.md
├── docs/                  Narrative, architecture, workflows, decision trees, audits
├── agent-spec/            Sanitized operations-agent build specification
├── code/
│   ├── court-forms/       Python service that fills MO and IL court PDFs from Airtable
│   ├── audit-scripts/     TypeScript scripts used for controlled lifecycle audits
│   └── practice-dashboard/ React dashboard reading live Airtable data
└── samples/               Redacted client-facing deliverables (PDF)
```

## What I'd point a hiring manager or client to

- **Technical depth:** the PDF pipeline in `code/court-forms/` (field mapping, crossover cascades, linked-record resolution) and the callback hardening in [docs/06](docs/06-incident-root-cause-analyses.md).
- **Operational judgment:** the autonomy matrix and failure-triage tree in [docs/04](docs/04-decision-trees.md), and the cutover plan in [docs/09](docs/09-zapier-to-agent-replacement.md).
- **Communication:** the samples folder. Each one was written for a busy attorney, not an engineer.

---

<sub>© 2026 BoyTwigg AI LLC. Shared for portfolio purposes. Client-identifying information has been removed.</sub>
