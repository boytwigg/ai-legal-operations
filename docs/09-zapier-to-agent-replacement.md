# 09. Replacing Zapier with an AI Operations Agent

## Why

By October 2026 the firm had 23 live Zaps. They kept failing, and every recent failure had the same root cause: a person left a field blank, and Zapier passed the blank along until an outside service rejected it. Zapier can filter, but it can't notice that something is missing, ask the attorney for it, wait, and pick the work back up.

The decision: **remove Zapier entirely and have an AI agent do the integration work**, with validation before every step and a human in the loop for anything it can't resolve.

## Design

```mermaid
flowchart TB
    subgraph Wake["How the agent wakes"]
        W1[Webhooks: Cal.com, BHuman,<br/>Airtable automations]
        W2[15-minute safety sweep]
        W3[Schedules: 8 AM weekdays,<br/>Friday, monthly]
        W4[Inbox: receptionist summaries]
    end
    subgraph Agent["Operations agent"]
        V[Validate inputs]
        I[Idempotency check<br/>write-back fields]
        X[Act through connections]
        LG[Log every action]
    end
    subgraph Out["Outputs"]
        A1[Airtable writes]
        A2[Portal, video, PDFs, Drive]
        A3[Approved client emails]
        A4[Attorney: alerts and summaries]
        A5[Builder: technical issues only]
    end
    W1 & W2 & W3 & W4 --> V --> I --> X --> LG
    X --> A1 & A2 & A3
    LG --> A4 & A5
```

### Key decisions

| Decision | Choice | Reason |
|---|---|---|
| Primary trigger | Webhooks plus a 15-minute sweep | Webhooks are fast but lossy. The sweep guarantees nothing is missed. The client accepted 15 minutes as the worst case to control cost |
| Duplicate prevention | Write-back fields plus a Processing status | Survives double webhooks and overlapping sweeps |
| Run history | New Agent Activity Log table in Airtable | Replaces Zapier's task history and feeds the monthly audit |
| Who it reports to | The attorney only, in plain language | The builder gets technical issues by email, once per issue |
| Auto-send emails | Only the two templates Zapier already sent automatically | No new client-facing behavior without approval |
| Native Airtable automations | Keep | They aren't Zapier and they work. The agent checks they ran |
| PDF service | Retire the hosted service; agent runs the same scripts | One less server. Compare outputs to the last good PDFs before retiring |
| Portal | Keep one Zap until the vendor question is resolved | See decision tree 7 in [04](04-decision-trees.md) |

## Zap-by-zap replacement map

| Zap | Replacement trigger | Agent behavior | Improvement over the Zap |
|---|---|---|---|
| Booking intake + conflict check | Cal.com webhook to agent; sweep via Cal.com API | Lead, consultation, pipeline, conflict check, email verification | Alerts the attorney on a potential conflict immediately |
| Retained → Case | Airtable automation signal; sweep "Retained, no case" | Validate, find/create contact and case, Drive folder | Asks for missing name or email instead of failing |
| Case → Portal | Same run, or qualifying-case signal | Create portal, write back ID | Never sends a blank name |
| Video generation | Same run | API call with the agent's own callback URL | First name trimmed and checked |
| Video callback | Vendor callback; sweep "ID, no URL after 2 h" | Write URL, send welcome email once | Checks render status for stuck videos; failures go to the attorney |
| Review request | Case closed signal; daily sweep | Send approved template, set date | Closing checklist: billing, trust balance, Drive folder |
| Deadline reminders | 8 AM schedule | All deadlines in one grouped email | Zap only handled the first match per day |
| Email verification | Part of intake and retention | Verify, flag invalid | Skips blank emails |
| 13 court-form PDF Zaps + hosted service | Sweep of each Ready for Review view | Fill, attach, email, mark done | One process instead of 14 moving parts |
| 2 phone-system Zaps | Receptionist emails | Match callers to leads, list unbooked callers | Phone system already replaced |
| Court-email logger (disabled) | Not rebuilt | Only if the attorney confirms the use case | |
| 7 empty drafts | n/a | Delete | |

## What had to be redone

1. **Export every Zap's configuration before turning anything off.** I pulled all 32 Zaps (templates, field maps, filters, vendor IDs) and produced a redacted spec with secrets removed.
2. **Move credentials out of Zapier** into the agent's connections. One API key that sat in plain text in an old guide was flagged for rotation before reuse.
3. **Reconnect Airtable to the right account.** The old connection had expired, and the reconnect flow kept picking up the builder's own Airtable account from the browser. Fixed by signing in as the client's account in the agent's browser.
4. **Airtable groundwork:** Agent Status, Agent Last Run, and Agent Note fields; the Activity Log table; sweep views; four small Airtable automations that ping the agent's webhook.
5. **Repoint vendors:** Cal.com webhook to the agent; new videos call back to the agent; leave the old callback Zap on until in-flight videos finish.
6. **Investigate the vendor API gap** for the portal (plan tier and OAuth allowlist), and write the outreach for the new agent to send after approval.

## First diagnostic run

Before writing the spec, I reconnected Airtable and traced the two most recent Zap failures:

- **Portal failure:** a new client was entered with only a name; the case was created eight minutes later with no email. The portal step had nothing to invite.
- **Verifier failure:** three days later, a blank contact was created and linked to the same case, which sent an empty address to the verifier.

Neither was a configuration bug. Both were exactly the kind of gap the agent is built to catch: stop, mark the record, ask the attorney for the email, finish setup when it arrives.

## Cutover plan

| Phase | Work |
|---|---|
| 0. Setup | Connections, live schema pull, attorney added as contact, spec loaded as agent guidance, Zap inventory confirmed |
| 1. Recheck | Workflows not retested since the August audit: PDFs, reminders, review request, verifier. Report before changing anything |
| 2. Airtable groundwork | Tracking fields, log table, sweep views, signal automations (builder approves each) |
| 3. Credentials | Rotate and connect remaining services; vendor outreach |
| 4. Cutover | One workflow at a time, lowest risk first; Zap off and agent on in the same sitting; 7-day watch |
| 5. Wrap up | Cancel Zapier after 30 clean days; plain-language "what changed" note to the attorney; monthly audits begin |

The full sanitized specification is in [`agent-spec/OPERATIONS_AGENT_SPEC.md`](../agent-spec/OPERATIONS_AGENT_SPEC.md).
