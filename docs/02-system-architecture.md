# 02. System Architecture

## Design goals

1. **One system of record.** Airtable holds every lead, case, deadline, and document link. Other tools read from it and write back to it.
2. **Each tool does one job.** Cal.com books and collects payment. LaunchBay is the client-facing portal. BHuman makes videos. Drive stores files. Gmail sends.
3. **The client owns everything.** All accounts are in the attorney's name. Credentials never live in documents.
4. **Every automated step can run twice safely.** Each write is keyed on something that already exists, so a repeated trigger finds the earlier result instead of creating a new one.

## System map

```mermaid
flowchart LR
    subgraph Intake
        P[Phonely AI receptionist]
        C[Cal.com + Stripe<br/>paid consultation]
    end
    subgraph SoR["Airtable (system of record)"]
        G[(Grow base<br/>Leads · Consultations<br/>Client Pipeline · Referrals)]
        M[(Manage base<br/>Cases · Contacts · Deadlines<br/>Documents · Trust · 13 court-form tables)]
    end
    subgraph Services
        R[Reoon<br/>email verification]
        B[BHuman<br/>personalized video]
        L[LaunchBay<br/>client portal]
        PDF[Court-form PDF service<br/>Python / PyMuPDF]
    end
    subgraph Delivery
        GM[Gmail]
        D[Google Drive<br/>Client Matter Files]
    end

    P -- post-call summary --> GM
    C -- booking webhook --> G
    G -- Stage = Retained --> M
    M -- new contact email --> R
    G -- retained client first name --> B
    B -- render-complete callback --> G
    M -- qualifying case --> L
    L -- project ID write-back --> M
    M -- Ready for Review --> PDF
    PDF -- filled PDF --> M
    G -- video URL --> GM
    M -- review request, reminders --> GM
    M -- folder link --> D
```

The integration layer between these systems was Zapier through August 2026. [09-zapier-to-agent-replacement.md](09-zapier-to-agent-replacement.md) describes the move to an AI agent.

## Why two bases

| | Grow | Manage |
|---|---|---|
| Purpose | Everyone who might become a client | Everyone who is a client, and everyone in their case |
| Volume | High, mostly short-lived | Lower, long-lived |
| Sensitivity | Contact details, matter type | Court data, SSNs on forms, trust money |
| Who edits | Intake and marketing | Attorney |

Keeping prospects out of the case base kept the case base small and sensitive data contained. The handoff between the two is one event, **Stage changes to Retained**, which made it easy to audit.

## Data model

### Grow (6 tables, 126 fields)

```mermaid
erDiagram
    LEADS ||--o{ CONSULTATIONS : books
    LEADS ||--|| CLIENT_PIPELINE : "tracked in"
    CONSULTATIONS }o--|| CLIENT_PIPELINE : "feeds"
    LEADS }o--|| REFERRAL_SOURCES : "came from"
    LEADS ||--o{ INTAKE_DOCUMENTS : uploads
```

### Manage (40 tables, about 1,720 fields)

```mermaid
erDiagram
    CONTACTS ||--o{ CASES : "primary client of"
    CASES ||--o{ KEY_DATES : has
    CASES ||--o{ CASE_DEADLINES : has
    CASES ||--o{ COURT_EVENTS : has
    CASES ||--o{ TASKS : has
    CASES ||--o{ DOCUMENTS : has
    CASES ||--o{ EXHIBITS : has
    CASES ||--o{ TRUST_TRANSACTIONS : has
    CASES ||--o{ TIME_ENTRIES : has
    CASES ||--o{ INVOICES : has
    CASES ||--o{ CASE_CORRESPONDENCE : has
    DEADLINE_TEMPLATES ||--o{ KEY_DATES : generates
    TRUST_ACCOUNTS ||--o{ TRUST_TRANSACTIONS : holds
    TRUST_ACCOUNTS ||--o{ MONTHLY_RECONCILIATIONS : reconciled
    CASES ||--o{ INTAKE_FORMS : "client fills"
    INTAKE_FORMS ||--o{ COURT_FORMS : "crossover data"
    CASES ||--o{ COURT_FORMS : "attorney prepares"
```

**Table groups in Manage**

| Group | Tables | Notes |
|---|---|---|
| Core | Cases (159 fields), Contacts (84), Tasks, Documents, Court Events, Key Dates, Case Deadlines, Case Correspondence | Cases is the hub; most tables link to it |
| Deadlines | Deadline Templates, Key Dates, Case Deadlines | Templates hold court-rule offsets; date changes on a case generate Key Dates |
| Trust accounting | Trust Accounts, Trust Transactions, Monthly Reconciliations, Supervisory Plan, Unclaimed Funds | Built to support three-way reconciliation requirements for client trust accounts |
| Litigation | Exhibits, Court Events | Exhibits link to source documents and sponsoring witnesses |
| Billing | Time Entries, Invoices, Invoice Line Items | Structure in place; automation deferred to the attorney's decision |
| Client intake forms (8) | General, Domestic, State 1 Dissolution, Child Support, Probate, Adult Adoption, Adult and Minor Guardianship | Filled by the client through Airtable forms, prefilled with case links |
| Court forms (13) | 6 State 1, 7 State 2 | Attorney-prepared, filled partly from intake data, rendered to PDF |

### Field design conventions

- **Stable duplicate keys.** Every cross-base record stores the source record ID (for example, the Grow pipeline record ID on the Manage case). Lookups use that ID, never a name.
- **Write-back fields for every external call.** Portal Project ID, BHuman Generated Video ID, Video URL, Review Requested date, Email Verified. A blank field means "not done yet"; a filled field means "never do it again."
- **Helper fields for brittle integrations.** For example, a plain-text first-name field for the video service, because the integration could not read Airtable's formula output reliably.
- **Status fields on court forms** (Ready for Review, PDF Generated) drive the PDF pipeline; anything that stays in Ready for Review after a run is visibly unfinished.

## Automation inventory (as of August 2026)

| Layer | Count | Examples |
|---|---|---|
| Native Airtable automations | 13 plus 8 stage-advance | Consultation outcome to pipeline stage, intake form auto-send, deadline generation, case stage advance on date entry |
| Zapier | 23 live | Booking intake with conflict check, Retained to Case, Case to portal, video generation and callback, 13 PDF triggers, review request, deadline reminders, email verification |
| External service | 1 | Court-form PDF service on Render (Flask) |

## Security and privacy decisions

- Credentials stored only in platform connections, never in guides or notes. One old setup guide that contained an API key in plain text was flagged for key rotation.
- The PDF service requires a shared secret on every request and serves generated files from temporary storage that expires after 10 minutes.
- Test traffic uses a controlled inbox owned by the builder. Real clients are never used to test.
- Signed documents live only in Drive and Airtable, by policy.
