<div align="center">

# AI Legal Operations

**A solo law practice rebuilt as one connected system, from first booking to case closing.**

Built for a solo attorney practicing in two states.

**[See it in 60 seconds](#see-it-in-60-seconds)** · **[How it works](#how-it-works)** · **[Key decisions](#key-decisions)** · **[Results](#results)**

</div>

<p align="center"><img src="assets/cover.png" alt="AI Legal Operations: a solo law practice rebuilt as one connected system" width="100%"></p>

> A portfolio of how I think and work over an eight-month engagement. Client names, record IDs, credentials, contact details and account pricing are removed or replaced with placeholders.

## See it in 60 seconds

| If you want to see... | Open |
|---|---|
| The court-form PDF pipeline, the deepest technical piece | [code/court-forms/](code/court-forms/) |
| How I decide when an agent can act alone | [docs/04-decision-trees.md](docs/04-decision-trees.md) |
| Root-cause write-ups of real failures | [docs/06-incident-root-cause-analyses.md](docs/06-incident-root-cause-analyses.md) |
| Client-facing deliverables, written for a busy attorney | [samples/](samples/) |
| One agent responsibility, written as a standalone skill | [agent-spec/sample-skill/](agent-spec/sample-skill/) |

## At a glance

| | |
|---|---|
| **Built for** | A solo attorney practicing family law, probate and estates in State A and State B |
| **What it does** | Runs the client lifecycle from paid booking to closing in one system of record |
| **Scope** | 46 tables, about 1,850 fields, 20 court-form templates, 1,064 documents migrated |
| **Stack** | Airtable, Cal.com, Stripe, Zapier, Google Drive, Python, TypeScript, React, Tasklet AI agents |
| **My role** | Audited, designed, migrated, automated, tested, and specified the AI agent replacement |

## The problem

The attorney ran the practice out of a legacy case-management platform, a phone system, a booking page and an email inbox. Nothing talked to anything else.

Every new client meant retyping the same facts into four places. Every court packet meant filling dozens of PDF fields by hand. Deadlines lived in a calendar and in memory.

The old platform was also being retired. Doing nothing meant losing years of documents.

## What I built

Six workstreams over eight months, each building on the last.

- **Operations audit.** Mapped every workflow and turned the gaps into a prioritized plan.
- **System of record.** A two-base Airtable design covering leads, consultations, cases, deadlines, trust accounting, exhibits and 13 court-form tables.
- **Data migration.** 844 contacts, 31 matters, billing history and 1,064 documents moved into Airtable and Google Drive, with a file-level reconciliation.
- **Lifecycle automation.** Paid booking, conflict check, retention, case creation, client portal, personalized welcome video, court-form PDFs, deadline reminders and closing.
- **Audit and hardening.** Staff-style tests, adversarial callback tests and duplicate-prevention checks, written up as client-shareable reports.
- **AI agent replacement plan.** A full spec, a zap-by-zap migration map and a one-workflow-at-a-time cutover plan to replace Zapier with an operations agent.

## How it works

```mermaid
flowchart LR
    B[Paid booking] --> C{Conflict check}
    C -->|clear| R[Retention]
    C -->|possible match| A[Flag to attorney]
    R --> S[(System of record)]
    S --> P[Case, portal,<br/>Drive folder, video]
    S --> F[Court-form PDFs]
    S --> D[Deadlines and<br/>reminders]
    S --> X[Closing]
    V[Validation gates] -.-> S
```

One stage change in the system of record kicks off everything downstream. Validation gates check the data before any step runs. Duplicate guards make sure each client gets exactly one case, portal, video and email.

Full detail: [architecture](docs/02-system-architecture.md) and [every workflow, with guards](docs/03-client-lifecycle-workflows.md).

## Key decisions

**1. Exactly once, every time.** Six external services touch each new client, and triggers sometimes fire twice. Every step checks for an existing record before it creates one.

**2. Broken automation or bad data?** Most failures came from automations handed blank or malformed data. That finding changed the architecture. It led to validation gates, then to an agent that checks data before acting.

**3. Test live systems honestly.** Audits ran against production without faking results, paying fake invoices or emailing real clients. The method is in [docs/05](docs/05-testing-and-audit-method.md).

**4. Clear authority for the agent.** The agent acts alone on routine work. It stops for the attorney on anything legal, financial or client-facing.

**5. Cut over one workflow at a time.** Each zap moves to the agent only after its replacement proves itself. Nothing breaks all at once. See [docs/09](docs/09-zapier-to-agent-replacement.md).

More in [decision trees](docs/04-decision-trees.md) and [principles and lessons](docs/10-principles-and-lessons.md).

## Results

| Area | Before | After |
|---|---|---|
| New client setup | Manual entry into 4 systems | One stage change creates the case, portal, Drive folder and welcome video |
| Conflict checks | From memory | Automatic name match at booking, flagged to the attorney the same day |
| Court packets | Hand-filled PDFs | 20 templates and about 4,800 fields, filled from intake data with 101 fields reused across forms |
| Deadlines | Calendar and memory | Generated from court-rule templates, with reminders at 30, 14, 7 and 1 days |
| Documents | Locked in a retiring platform | 1,064 files reconciled into one archive, linked from each case |
| Reliability | Silent failures on blank data | Validation gates, duplicate guards and audit reports |

The bigger win is ownership. Every account is in the attorney's name, and the documentation is written so the practice keeps running without me.

## What it can and cannot do

**It can**
- Create a complete case setup from one stage change
- Fill a court packet from what the client already submitted
- Generate deadlines and reminders from court-rule templates
- Catch bad data before it breaks a downstream step

**It cannot, by design**
- Clear a potential conflict. Only the attorney does that.
- Send anything client-facing, legal or financial without attorney approval
- Act on records that fail validation. It stops and flags them instead.

## Repository contents

```
├── README.md
├── assets/                 Cover image
├── docs/                   Narrative, architecture, workflows, decision trees, audits
├── agent-spec/             Sanitized operations-agent build specification, plus a sample skill
├── code/
│   ├── court-forms/        Python service that fills State A and State B court PDFs
│   ├── audit-scripts/      TypeScript scripts for controlled lifecycle audits
│   └── practice-dashboard/ React dashboard reading live Airtable data
└── samples/                Redacted client-facing deliverables (PDF)
```

## What's not in this repo

- The client's identity, clients, matters or any real records
- Record IDs, base IDs, webhook URLs, credentials and account pricing
- Contact details tied to the practice

---

<div align="center">

**Built by [Alex Malebranche](https://github.com/boytwigg) at [BoyTwigg AI](https://github.com/boytwigg/BoyTwigg-AI)**

Want something like this for your practice? **[Book a call](https://boytwigg.youcanbook.me/)** · [me@boytwigg.ai](mailto:me@boytwigg.ai) · [boytwigg.ai](https://www.boytwigg.ai)

[![Docs check](https://github.com/boytwigg/ai-legal-operations/actions/workflows/docs-check.yml/badge.svg)](https://github.com/boytwigg/ai-legal-operations/actions/workflows/docs-check.yml)

<sub>© 2026 BoyTwigg AI LLC. Shared for portfolio purposes. Client-identifying information has been removed.</sub>

</div>
