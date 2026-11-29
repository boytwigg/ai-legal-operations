# 04. Decision Trees

These are the rules I used to make consistent calls across the project. Most of them started as a single bad incident and became a standing rule.

---

## 1. Before any step that creates something outside Airtable

Used for: cases, portals, videos, emails, review requests, PDFs.

```mermaid
flowchart TD
    A[Trigger received] --> B{Write-back field for this step<br/>already filled?}
    B -- Yes --> X[Stop. Already done.<br/>Log as duplicate trigger]
    B -- No --> C{Record marked Processing<br/>less than 30 min ago?}
    C -- Yes --> Y[Stop. Another run owns it]
    C -- No --> D{Required inputs present<br/>and non-blank after trim?}
    D -- No --> N[Mark Needs Attorney<br/>ask for the missing detail<br/>do not call the service]
    D -- Yes --> E[Mark Processing]
    E --> F[Call external service]
    F --> G{Success?}
    G -- Yes --> H[Write result back<br/>Mark Done]
    G -- No --> T[Go to failure triage]
```

**Why:** every duplicate and every blank-record incident in this project came from skipping one of these boxes. The write-back field is the memory. If it's blank, the step hasn't happened. If it's filled, it never happens again.

---

## 2. Failure triage: fix the system or fix the data?

Rule: identify the exact failure pattern before changing a live workflow.

```mermaid
flowchart TD
    A[Run failed] --> B[Read the actual step input and output<br/>not just the error label]
    B --> C{Were the inputs valid?}
    C -- No: blank or malformed data --> D{Where did the bad data come from?}
    D -- A person skipped a field --> E[Ask for the detail.<br/>Add a validation gate<br/>so it stops earlier next time]
    D -- An upstream step mapped it wrong --> F[Fix the mapping.<br/>Retest that hop only]
    C -- Yes: inputs were fine --> G{Vendor or config issue?}
    G -- Vendor: entitlement, API change,<br/>placeholder responses --> H[Escalate to vendor<br/>with run evidence.<br/>Ask for the supported pattern]
    G -- Config: filter, path, mapping --> I[Fix in a draft.<br/>Test with controlled record.<br/>Publish]
    E & F & H & I --> J{Did the failure create<br/>partial records or send anything?}
    J -- Yes --> K[Find and clean up.<br/>Confirm nothing reached a client]
    J -- No --> L[Document and close]
    K --> L
```

**Never:** replay a failed run manually just to make it green, or write the expected downstream result by hand. That hides the defect.

**Real outcomes of this tree:**

| Incident | Branch | Fix |
|---|---|---|
| Portal creation "Missing required fields" | Bad data, upstream mapping | Corrected name mapping; added non-blank name gate |
| Video URL showed "Test success" | Vendor placeholder responses | Vendor provided API and callback pattern; rebuilt |
| Blank correspondence records | Config: create step reachable after failed lookups | Disabled; redesign spec written |
| Verifier failed on blank contact | Bad data, person skipped a field | Skip-blank gate; asked attorney for the missing email |

---

## 3. Who decides: agent, attorney, or builder?

```mermaid
flowchart TD
    A[Proposed action] --> B{Legal judgment?<br/>conflicts, advice, filing,<br/>form approval}
    B -- Yes --> AT[Attorney decides]
    B -- No --> C{Sends something to a client?}
    C -- Yes --> C2{Exact pre-approved template,<br/>already sent automatically before?}
    C2 -- No --> AT
    C2 -- Yes --> AG[Agent acts]
    C -- No --> D{Spends money, deletes data,<br/>or changes a vendor plan?}
    D -- Yes --> AT
    D -- No --> E{Changes Airtable structure<br/>or integration design?}
    E -- Yes --> BL[Builder approves]
    E -- No --> F{Routine, reversible,<br/>internal?}
    F -- Yes --> AG
    F -- No --> AT
```

| Agent acts alone | Attorney approves | Builder approves |
|---|---|---|
| Create leads, cases, folders, portals from validated data | Conflict clearance, decline emails | New fields, tables, automations |
| Send the welcome-video and review-request templates | Any new or edited client email | Changes to integration logic |
| Generate court PDFs for review | Approving and filing forms | Credential rotation |
| Morning summary, deadline alerts, health checks | Deleting records or files, plan upgrades | |

---

## 4. How the agent wakes up

```mermaid
flowchart LR
    subgraph Fast path
        W[Webhook from Cal.com,<br/>BHuman, or Airtable]
    end
    subgraph Guarantee
        S[Sweep every 15 min:<br/>query views for unfinished work]
    end
    subgraph Rhythm
        D[Weekday 8 AM: deadlines,<br/>summary]
        F[Friday: weekly summary]
        State 1[Monthly: audit]
    end
    W --> P[Same idempotent handler]
    S --> P
    D --> R[Reports]
    F --> R
    State 1 --> R
```

**The sweep is the guarantee; webhooks only make it faster.** Webhooks get lost, expire, or arrive twice. A sweep that asks "which retained clients have no case?" catches all of those cases, and the idempotency tree makes double-processing harmless. Sweep views used:

- Retained, no Manage case
- Qualifying case, no portal ID
- Generation ID present, no video URL after 2 hours
- Closed, no review requested
- Each court-form "Ready for Review" view

---

## 5. Was the test a pass?

```mermaid
flowchart TD
    A[Trigger under test] --> B{Did we trigger it the way<br/>staff would?}
    B -- No: we skipped it --> BY[Report BYPASSED<br/>never PASSED]
    B -- Yes --> C{Did the live workflow produce<br/>the result on its own?}
    C -- No: we wrote it by hand --> INV[Invalid test. Redo]
    C -- Yes --> D{Exactly one of each artifact?}
    D -- No --> FAIL[FAIL: duplicate or missing]
    D -- Yes --> E{Repeat trigger and<br/>unrelated edit produce nothing?}
    E -- No --> FAIL
    E -- Yes --> PASS[PASS]
```

Example: the paid booking step was reported as **bypassed** in the August audit because completing it meant a real payment. The downstream chain was tested from an equivalent post-consultation state. The report says exactly that.

---

## 6. Keep, fix, or retire a legacy automation

```mermaid
flowchart TD
    A[Legacy automation found] --> B{Does anyone still need<br/>what it produces?}
    B -- No --> C{Does it conflict with<br/>a current workflow?}
    C -- Yes --> R1[Switch off now. Document why]
    C -- No --> R2[Switch off at next cleanup]
    B -- Yes --> D{Does it fail or create<br/>bad records?}
    D -- No --> K[Keep. Add to monitoring]
    D -- Yes --> E{Is the business purpose<br/>confirmed by the owner?}
    E -- No --> R3[Disable. Ask the owner.<br/>Rebuild only with confirmed spec]
    E -- Yes --> FX[Rebuild with gates,<br/>test, then enable]
```

---

## 7. Client portal integration: three options when the API is gated

When moving the portal step off Zapier, the portal vendor's MCP connector turned out to require a higher plan, and its OAuth only accepted a short list of AI apps.

```mermaid
flowchart TD
    A[Need: create portal project<br/>and invite client] --> B{Vendor answers:<br/>plan access, allowlist,<br/>client-invite capability}
    B -- All yes --> C{Attorney approves<br/>plan upgrade?}
    C -- Yes --> OA[Option A: agent uses MCP.<br/>Retire last Zap]
    C -- No --> OB
    B -- Any no --> OB[Option B: keep ONE Zap for portal only.<br/>Agent validates data before it reaches the Zap]
    OB --> Q{Zap still unreliable?}
    Q -- Yes --> OC[Option C: browser automation.<br/>Slowest, most fragile, last resort]
    Q -- No --> KEEP[Stay on B]
```

The interim default is Option B. It costs nothing, removes the failure cause (bad input data), and leaves the upgrade decision with the person who pays for it.

---

## 8. Cutover: one workflow at a time

```mermaid
flowchart TD
    A[Pick next workflow<br/>lowest risk first] --> B[Build agent version]
    B --> C[Test as staff would,<br/>controlled inbox]
    C --> D{Pass?}
    D -- No --> B
    D -- Yes --> E[Same sitting: Zap OFF, agent ON]
    E --> F[Watch 7 days]
    F --> G{Clean?}
    G -- No --> H[Zap back ON, agent OFF.<br/>Triage]
    H --> B
    G -- Yes --> I[Archive Zap]
    I --> J{Any Zaps left?}
    J -- Yes --> A
    J -- No --> K[30 clean days, then cancel Zapier]
```

Order: deadline reminders, review request, email verification, court PDFs, booking intake, then the whole retention chain as one unit. A workflow is never live in two places at once.
