# 05. Testing and Audit Method

Testing a live law-firm lifecycle has three constraints: real clients must never receive test emails, real payments must not be made, and results must come from the live workflows themselves. This is the method I used for the August 2026 end-to-end audit.

## Rules

1. **Trigger it the way staff would.** If the attorney retains a client by changing a pipeline stage, the test changes that stage. No calling the downstream step directly.
2. **Never manufacture downstream results.** If the test needs a case, the workflow creates the case. If I write it by hand, the test is invalid.
3. **Controlled recipient.** Every test client uses an inbox I own, so every email that goes out can be counted.
4. **Count artifacts, not runs.** "The Zap ran" proves little. The questions are: how many cases, portals, videos, and emails exist for this client? The answer must be exactly one.
5. **Try to break it.** Repeat triggers, unrelated edits, replayed callbacks, missing fields, malformed payloads.
6. **Report bypassed steps as bypassed.** The paid booking step was skipped to avoid a real charge, and the report says so in the first paragraph.
7. **Restore everything.** Test records are cleaned up and any field touched by a bad test is restored and re-verified.

## Audit procedure

```mermaid
flowchart TD
    A[Baseline snapshot:<br/>case count, portal IDs,<br/>video IDs, email count] --> B[Create fresh controlled client<br/>at pre-retention stage]
    B --> C[Observe: nothing downstream yet]
    C --> D[Staff action: Stage = Retained]
    D --> E[Poll until each artifact appears<br/>or times out]
    E --> F[Wait for real video render<br/>and real callback]
    F --> G[Post snapshot: exactly one<br/>of each artifact?]
    G --> H[Unrelated edit on same record]
    H --> I[Replay genuine callback]
    I --> J[Send callback with no ID]
    J --> K[Final snapshot: nothing changed]
    K --> L[Mailbox search: exactly one email]
    L --> M[Clean up and write report]
```

The baseline, polling, and snapshot steps were scripts (see [`code/audit-scripts/`](../code/audit-scripts/)). Each poll read Airtable directly and saved state to JSON so the before and after could be compared field by field.

## Trigger and outcome matrix (redacted)

| Trigger or safeguard | Method | Result |
|---|---|---|
| Pre-retention safety | Fresh pipeline record held at "Yet to Qualify" | No case, no video request |
| Staff retention action | Changed only Stage to Retained | Live workflows started on their own |
| Grow to Manage | Duplicate key = source record ID | Existing contact found; exactly one case created |
| Manage to portal | Qualifying case reached portal workflow | One portal project created; ID written back |
| Video generation | Live API call from the retention chain | One generation ID written to the same record |
| Video completion | Waited for real render and callback | Real video URL written; exactly one welcome email |
| Later unrelated edit | Changed Next Step only | Nothing downstream changed |
| Exact callback replay | Replayed genuine payload | Passed entry gate, found record, stopped at duplicate filter. No write, no email |
| Missing-ID callback | Video URL with no ID | Stopped at entry gate before any lookup |
| Outreach count | Mailbox search for the audit window | Exactly one welcome email |
| Paid booking | Not run | **Bypassed**: no payment made or recorded |

## What adversarial testing found

An early malformed-callback test used a payload without the lowercase `id` field the workflow expected. The lookup then ran with a blank ID and matched an unrelated test record, writing a video URL into it. I:

1. Restored the field to blank immediately and verified it stayed blank.
2. Searched the mailbox to confirm no extra email went out.
3. Added an entry gate requiring both `id` and `video_url` before any lookup (v4).
4. Reran the missing-ID test against v4 and confirmed it stopped before the lookup.
5. Wrote it up in the client-facing report, including that the issue was caused by my test.

That last point matters. A report that only lists passes is less useful than one that shows what broke, why, and how it was closed.

## Report format

Each audit report follows the same structure so a non-technical reader can stop after the first section:

1. **Executive outcome** in two or three sentences, including anything excluded.
2. **Trigger and outcome matrix.**
3. **Evidence:** record references, run timestamps, artifact counts.
4. **Issues found and remediation.**
5. **Changes made**, with published version numbers.
6. **Exceptions** (what was bypassed and why).
7. **Final assessment and what remains outside scope.**

A related redacted report, a 12-page "promised vs. delivered" project audit, is in [`samples/delivery-audit.pdf`](../samples/delivery-audit.pdf).
