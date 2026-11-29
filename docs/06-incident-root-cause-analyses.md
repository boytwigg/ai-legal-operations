# 06. Incident Root-Cause Analyses

Five real failures, written up the way I write them for clients: what happened, the evidence, the cause, the fix, and the rule it produced. Names and identifiers are removed.

---

## RCA-1. Portal creation failed with "Missing required fields"

**Symptom:** the case-to-portal Zap failed several times in one evening, then succeeded later for a different client.

**Evidence:** run inputs showed the project name as `Client Portal - ` with nothing after the dash. An email was present. No user name was mapped. The portal vendor rejected the request. No project was created and nothing was written back, so no duplicates.

**Cause:** the upstream Grow-to-Manage step was not carrying the client's name onto the new case. The portal step built its project name from a blank field.

**Fix:** corrected the name mapping upstream; required non-blank client name and email, and blank Portal Project ID, before the portal call; mapped the user-name field explicitly.

**Rule:** validate inputs before calling an outside service. An error from the vendor is the last place to learn your data was blank.

**Recurrence:** in October 2026 the same failure happened for a new client entered with only a name and no email. The fix worked as designed; the data was missing at the source. That recurrence is what led to the AI-agent redesign: a person can skip a field, and the system has to catch it and ask.

---

## RCA-2. Video integration returned "Test success" instead of a video

**Symptom:** the native video-generation action reported success, but the Status and URL fields contained placeholder text.

**Evidence:** rendering is asynchronous. The vendor's native action returned immediately with sample values. Rendered videos appeared in the vendor dashboard later, but nothing linked them back to the Airtable record.

**Cause:** the native action was not designed to return completed results.

**Fix:** escalated to the vendor with run evidence. They confirmed the placeholders and supplied the supported pattern: direct API call with a `callback_url`, the generation ID in the immediate response, and a lookup endpoint for backfill. Rebuilt as two workflows (generation and callback) with the ID as the join key. Also worked with the vendor to fix a voice-entitlement issue that was repaired in the web app but not on the API path.

**Rule:** when an integration "succeeds" with values that look like samples, stop and confirm with the vendor before building on it.

---

## RCA-3. Blank records appearing in Case Correspondence

**Symptom:** empty rows in a correspondence table.

**Evidence:** a Gmail-to-Airtable Zap was triggered by a mailing-list email. Step 3 (find case by court case number) searched with the literal text of a formatter object, `{"output":{"_matched":false}}`, and failed. Step 4 (find contact) also failed. **Step 5 (create record) ran anyway**, with no fields mapped.

**Cause:** three defects stacked:
1. The Gmail trigger searched nearly the whole mailbox.
2. The case-number regex didn't match the firm's actual formats, and the formatter object was passed instead of the extracted value.
3. The create step was reachable even when both lookups failed. "Halted" lookups did not stop it.

**Fix:** disabled the Zap. Wrote a rebuild spec: narrow Gmail label or query, valid case-number patterns, explicit no-match routing, both lookups required to succeed before create, dedupe by Gmail message ID, all fields mapped. Rebuild is on hold until the attorney confirms this is still needed.

**Rule:** never rely on an upstream step halting to protect a downstream create. Put an explicit filter in front of every write.

---

## RCA-4. Attorney received contradictory "create the client manually" emails

**Symptom:** after a new case, the attorney got an email asking for the client to be created by hand in a portal tool no longer in use, while the automated portal was also being created.

**Evidence:** Zapier history showed a run one minute after the email, which looked like the cause. Inspection showed that Zap only read the already-sent email (it was the broad Gmail Zap from RCA-3). The real sender was a native Airtable automation triggered by Case Stage = Intake, whose only action was that email.

**Fix:** confirmed the automation had no other function, switched it off, changed nothing else, and documented it. Did not create a new test client, to avoid sending a real portal invitation just to prove a negative.

**Rule:** the run that appears right after a symptom is not always the cause. Trace the actual sender.

---

## RCA-5. Email verifier failed on a blank contact

**Symptom:** the email-verification Zap failed one evening.

**Evidence:** a contact record with no name, email, or phone was created and linked to a new client's case. The verifier was called with an empty address.

**Cause:** the trigger fired on contact creation with no check that an email existed.

**Fix (in the agent design):** skip contacts without an email; flag the blank contact to the attorney and ask for the missing detail instead of failing silently.

**Rule:** same as RCA-1. Most "integration failures" in a small firm are data-entry gaps. The integration layer should catch them and ask a person.

---

## The pattern across all five

| RCA | Root cause category |
|---|---|
| 1 | Missing data passed downstream |
| 2 | Vendor action returned placeholders |
| 3 | Write step not gated |
| 4 | Legacy automation still live |
| 5 | Missing data passed downstream |

Three of five came from writing or calling with data nobody had checked. That finding drove the decision to replace Zapier with an agent that validates before it acts. See [09](09-zapier-to-agent-replacement.md).
