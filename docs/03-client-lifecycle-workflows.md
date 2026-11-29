# 03. Client Lifecycle Workflows

Each workflow below lists its trigger, steps, guards (what stops it from running twice or on bad data), and who decides what. These are the production designs as of the August 2026 audit, and the same logic the AI agent was later specified to follow.

```mermaid
flowchart LR
    A[Call or web visit] --> B[Paid consultation booked]
    B --> C[Conflict check]
    C --> D[Consultation held]
    D -->|Retained| E[Case + portal + Drive folder]
    E --> F[Welcome video + email]
    E --> G[Matter-specific intake forms]
    G --> H[Court-form PDFs]
    E --> I[Deadlines and stage tracking]
    I --> J[Closed: review request, closing letter]
    D -->|Declined / no-show| K[Pipeline updated, follow-up]
```

---

## W1. Inquiry and phone calls

**Trigger:** inbound call to the AI receptionist.
**Steps:** the receptionist answers in the firm's voice, collects name, contact info, and matter type, and sends a post-call summary email to the firm inbox. The booking link goes to callers who qualify.
**Design choice:** the earlier phone system needed two Zaps (call connected, voicemail) to create records. Moving to an AI receptionist that emails structured summaries removed both Zaps. The agent design reads those emails, matches callers to existing leads by phone or email, and lists callers who never booked in the attorney's morning summary.

---

## W2. Paid booking and conflict check

**Trigger:** Cal.com booking webhook (consultation fee collected through Stripe at booking).

```mermaid
flowchart TD
    A[Booking webhook] --> B[Create Lead<br/>name, email, phone, matter type,<br/>description, referral source]
    B --> C[Create Consultation<br/>start time, format, fee, paid]
    C --> D[Create Client Pipeline record<br/>Stage = Yet to Qualify]
    D --> E{Conflict name provided?}
    E -- No --> F[Record: no name provided]
    E -- Yes --> G{Exact match on an<br/>existing lead or contact?}
    G -- No --> H[Conflict Details = No conflicts found]
    G -- Yes --> I[Conflict Flagged = true<br/>Details = matched record]
    I --> J[Alert attorney same day]
    F --> K[Verify email]
    H --> K
    J --> K
```

**Guards**
- Referral source maps to a fixed list of linked records (search, referral, social, other), so reports stay clean.
- A blank conflict name is written as "no name provided," never as "no conflict." Those mean different things to a lawyer.
- The conflict result is preserved on later updates to the same lead. A version of this workflow overwrote it; that was found and fixed in testing (v10).

**Human decision:** only the attorney clears a conflict or declines a prospect.

---

## W3. Consultation outcome to pipeline

**Trigger:** native Airtable automation when a consultation outcome is set.

| Outcome | Pipeline stage |
|---|---|
| Retained | Retained |
| Declined | Disqualified |
| Follow Up | Follow Up |
| No Show | No Show |

The agent design adds a check: any consultation with no outcome two days after the meeting goes on the attorney's list.

---

## W4. Retention to case to client portal

This is the most important chain. One staff action, changing a pipeline stage to **Retained**, has to produce exactly one of each downstream artifact.

```mermaid
sequenceDiagram
    participant S as Attorney
    participant G as Grow (Airtable)
    participant I as Integration layer
    participant M as Manage (Airtable)
    participant L as LaunchBay
    participant D as Drive
    S->>G: Stage = Retained
    G->>I: stage-change signal
    I->>I: Validate first name, last name, email
    alt any blank
        I->>S: Needs attorney: missing detail
    else all present
        I->>M: Find or create Contact by email
        I->>M: Find Case where Grow Pipeline Record ID = source ID
        alt case exists
            I->>I: Stop (already done)
        else no case
            I->>M: Create Case linked to Contact
        end
        I->>D: Create case folder, link on Case
        I->>M: Portal Project ID blank?
        alt blank and email present
            I->>L: Create project from template, invite client
            L-->>I: project ID
            I->>M: Write Portal Project ID
        end
    end
```

**Two routes, one result.** A case can also be entered directly in Manage (a walk-in, a referral from another lawyer). That route also creates a portal. Both routes converge on the same check: Portal Project ID blank and a valid client email present.

**Guards**
- Duplicate key is the immutable source record ID. Names change; record IDs don't.
- Trigger detection watches the Stage field only, through a last-modified field scoped to Stage. Editing any other field on a retained client does nothing.
- The portal step requires a non-blank client name. LaunchBay rejects a project named "Client Portal - " with "Missing required fields," which is how this guard was discovered.

**Retired:** a legacy automation that emailed the attorney instructions to create clients by hand in a previous portal tool. It fired at the same time and contradicted the new flow. It was traced, confirmed to have no other function, and switched off (see [06](06-incident-root-cause-analyses.md)).

---

## W5. Personalized welcome video

Rendering a personalized video takes minutes, so this is an asynchronous two-part workflow.

```mermaid
sequenceDiagram
    participant G as Grow record
    participant I as Integration layer
    participant B as BHuman API
    participant E as Gmail
    G->>I: Retained, Generated Video ID blank
    I->>I: Trim first name, stop if blank
    I->>B: POST campaign generation<br/>(first name, callback_url)
    B-->>I: generation ID
    I->>G: Write Generated Video ID
    Note over B: render (minutes)
    B->>I: callback {id, status, video_url}
    I->>I: Require id AND video_url
    I->>G: Find record by Generated Video ID
    alt Video URL already filled
        I->>I: Stop (duplicate callback)
    else blank
        I->>G: Write Video URL
        I->>E: Send welcome email once
    end
```

**Why it was built this way:** the vendor's native Zapier action returned placeholder values ("Test success") instead of the real video URL, because rendering finishes later. I escalated to the vendor, got their supported pattern (direct API call with a callback URL, plus a lookup endpoint for backfill), and rebuilt both halves around it.

**Guards, in order**
1. Generation only when Stage = Retained and Generated Video ID is blank.
2. Callback must carry both an ID and a video URL before any lookup happens. A callback without an ID used to search Airtable with a blank value, which matched the wrong record during testing. That gate was added in v4.
3. After lookup, a filled Video URL stops the run. The email is sent only on the run that writes the URL.
4. Failed renders go to the attorney, never to the client.

---

## W6. Onboarding documents

- At retention, the client gets a general intake form link.
- When the general intake is submitted, a native automation enriches the contact, creates or updates the case, and sends matter-specific intake forms using prefilled form URLs (for example, divorce gets dissolution intake, income and expenses, property statement, and parenting plan).
- State routing: Missouri and Illinois matters get different form sets, driven by a state field on the case.
- Open design items handed to the attorney: fee agreement variables and e-signature platform, and a written exception process for clients who pay cash and sign in person (receipt, payment record, scan to Drive and Airtable).

---

## W7. Court-form PDF generation

**Trigger:** a court-form record moves to **Ready for Review** (two forms use **Ready for PDF**).

```mermaid
flowchart TD
    A[Record enters Ready for Review view] --> B[POST table key + record ID<br/>with shared secret]
    B --> C[Fetch form record]
    C --> D[Resolve links: case, petitioner,<br/>respondent, children]
    D --> E[Fetch client intake records<br/>for the same case]
    E --> F[Apply crossover fields<br/>only where the court form is empty]
    F --> G[Transform: dates, currency,<br/>checkboxes, age from DOB, totals]
    G --> H[Fill PDF template fields]
    H --> I[Attach PDF to record<br/>Status = PDF Generated]
    I --> J[Email PDF to attorney]
    H -- template missing or error --> K[Error returned and logged.<br/>Record stays in review view]
```

**Key idea: crossover cascade.** The client already typed their income, marriage date, and children's names into an intake form. The attorney-prepared court form pulls those values automatically, but only into fields the attorney has left empty. Attorney edits always win.

**Scale:** 20 templates (13 Missouri, 7 Illinois), about 4,800 fillable fields across the full form library, 101 crossover mappings.

**Human decision:** the attorney reviews every generated PDF and files it. Nothing is filed automatically.

Code: [`code/court-forms/`](../code/court-forms/).

---

## W8. Active cases: stage advance and deadlines

**Stage advance:** 8 native automations, one per court date field. Entering a filing date sets the case to Filed; entering a service date sets it to Served; and so on through Judgment and Closed.

**Deadline generation:** each stage change creates Key Date records from Deadline Templates (court-rule offsets in days), with reminder dates calculated automatically.

**Reminders:** weekday morning run reads open deadlines within 30 days and applies each deadline's reminder schedule.

| Schedule options | Urgency labels |
|---|---|
| 30/14/7/1, 14/7/1, 7/3/1, 3/1, 1 day only (default 7 and 1) | 1 day or less: URGENT - TOMORROW · 7 or less: URGENT · 14 or less: Approaching · else Upcoming |

**Improvement found during the agent redesign:** the Zap version only processed the first matching deadline each day. The agent version processes all of them in one grouped email.

---

## W9. Email verification

**Trigger:** a new Manage contact with an email address.
**Steps:** call the verification API; "safe" or "valid" sets Email Verified, status, and timestamp. Invalid emails are flagged.
**Guard added after an incident:** skip blank emails. A blank contact record sent to the verifier caused a failure in October 2026.

---

## W10. Case closing

**Trigger:** Case Stage = Closed and Review Requested blank.

```mermaid
flowchart TD
    A[Case closed] --> B{Review Requested blank?}
    B -- No --> Z[Stop]
    B -- Yes --> C[Send review request<br/>approved template, review link,<br/>farewell booklet]
    C --> D[Set Review Requested = now]
    A --> E[Closing checklist]
    E --> F{Billing settled?}
    E --> G{Trust balance = $0?}
    E --> H{Drive folder complete?}
    F & G & H --> I[Report gaps to attorney]
    A --> J[Draft closing letter<br/>attorney approves]
```

The closing workflow was designed as six steps: final billing, closing letter, feedback request, referral ask, archive, and a farewell video (planned).

---

## W11. Retired or deliberately disabled

| Workflow | Why |
|---|---|
| Gmail to Airtable court-email logger | Searched the whole mailbox, used a case-number pattern that didn't match the firm's formats, and created blank records. Disabled. Rebuild only if the attorney confirms the use case, with a narrow filter, valid formats, no-match routing, and mapped fields. |
| Legacy portal-instructions email | Conflicted with the automated portal. Switched off. |
| Two phone-system Zaps | Replaced by the AI receptionist's summary emails. |
| Seven empty "Untitled" Zap drafts | Clutter. Marked for deletion. |
