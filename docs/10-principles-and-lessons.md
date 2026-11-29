# 10. Operating Principles and Lessons

These are the rules I'd carry into any operations build. Each one came from something that happened on this project.

## Principles

**1. Pick one system of record and say so out loud.**
Airtable holds the truth. Every other tool reads from it or writes back to it. When the legacy platform was retired, the policy was written down: signed documents live in Drive and Airtable only, and nothing writes to the old system.

**2. Every external step needs a memory field.**
Portal Project ID, Generated Video ID, Video URL, Review Requested date. Blank means not done. Filled means never again. That single convention handled most duplicate risk in the project.

**3. Key on IDs, never names.**
The Grow-to-Manage duplicate key is the source record ID. People fix typos in names; record IDs don't change.

**4. Validate before you call.**
Three of five incidents were blank data reaching an outside service. Checking first is cheaper than reading the vendor's error later.

**5. Find the cause before you fix anything.**
Read the actual step inputs and outputs. The run that appears right after a symptom may not be the cause (RCA-4). The error label may hide the real issue (RCA-1).

**6. Never fake a result to make a test pass.**
If the workflow didn't create it, the test didn't pass. If a step was skipped, call it bypassed.

**7. Test the way staff work.**
Change the field a person would change. Then try to break it: repeat it, edit something else, replay the callback, send it malformed.

**8. The sweep is the guarantee.**
Event triggers are fast and unreliable. A periodic "what's unfinished?" query catches everything they miss, and idempotent handlers make the overlap harmless.

**9. Draw the authority lines before you automate.**
The agent can create records, send two approved templates, and generate PDFs. Legal judgment, new client communication, money, and deletion stay with the attorney. Structural changes stay with the builder.

**10. One workflow, one place, at any moment.**
Never run the old and new version of a workflow at the same time. Cut over in the same sitting, watch for a week, then archive.

**11. The attorney keeps what the practice paid for.**
All accounts in the attorney's name. Documentation the attorney can follow without me. If the engagement ends, nothing stops working and nothing is held hostage.

**12. Report like the reader is busy.**
Outcome first, in plain language. Evidence second. What broke, including what I broke, and how it was closed. What's still open.

## Lessons

- **Low-code tools fail quietly on bad data.** The work of a small-firm integration layer is mostly noticing what's missing and asking a person. An agent with judgment and clear boundaries can do that job; a longer chain of filters can't.
- **Vendors' "native integrations" deserve a skeptical test.** One returned sample data as if it were real. Another gated its API behind a plan tier and an OAuth allowlist.
- **Legacy automations hide in more than one platform.** The contradictory email came from Airtable, not Zapier.
- **Migration "done" needs a manifest.** Without a list of what should exist, you can't prove what's missing.
- **Cost decisions belong to the person paying.** When a vendor upgrade would solve a problem, lay out the options with costs and let the client choose.
