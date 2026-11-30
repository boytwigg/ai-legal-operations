---
name: retained-client-setup
description: >-
  Sets up a newly retained client end to end: contact, case, document folder,
  client portal and welcome video, exactly once each. Use when a pipeline record
  moves to Retained, when the safety-net sweep finds a retained client with no
  case, or when the attorney asks why a new client has no portal or folder yet.
metadata:
  author: "Alex Malebranche, BoyTwigg AI"
  version: "1.0.0-sample"
  status: "Portfolio sample. A trimmed, generic version of one responsibility from the full agent spec."
---

# Retained client setup (sample)

When a prospect becomes a client, five things must exist: a contact, a case, a
document folder, a portal invite and a welcome video. Each must exist exactly
once. The attorney should never have to create any of them by hand, and the
client should never receive two of anything.

## When this runs

- **Instant:** a pipeline record's stage changes to Retained.
- **Safety net:** the 15-minute sweep finds a Retained record with no linked case.

Both paths run the same steps. The sweep is the guarantee. If the instant
signal is missed, the sweep catches it within 15 minutes.

## Steps

### 1. Validate before anything else

Required: first name, last name and email.

If any are blank, stop. Mark the record **Needs Attorney**, note which field is
missing, and ask the attorney for it. Do not call any outside service with a
blank or placeholder value. Most failures in the old automation came from
exactly that.

### 2. Find or create the contact

Look up the contact by email. Use the existing one if found. Create one only if
nothing matches.

### 3. Find or create the case

Look up the case by the pipeline record's ID. That ID is the duplicate key, so
a second trigger for the same client finds the first case instead of making a
new one.

### 4. Create and link the document folder

Create one folder per case in the client files archive and link it on the case.
Skip this step if the case already has a folder link.

### 5. Create the portal, once

Create the portal project only if the case has no portal project ID and the
email is present. Write the project ID back to the case immediately. That
write-back is what stops a second portal later.

### 6. Start the welcome video

Hand off to the welcome video step, which has its own guard: it only starts a
video when no generation ID exists yet.

## Tracking

Before any outside call, set the record to **Processing**. After the write-back
is confirmed, set it to **Done**. Log one row per action. If a step fails, the
record stays visible instead of silently half-finished.

## Rules

- **Check before every step that it hasn't already happened.** One client, one
  case, one folder, one portal, one video.
- **Find the cause before retrying.** Never fake or hand-build a downstream result.
- **Stay inside your authority.** This skill sets up records. It sends no client
  email beyond the approved welcome template, and it gives no legal advice.
- **No technical detail to the attorney.** Technical problems go to the builder.

See the guard checklist in [references/idempotency-guards.md](references/idempotency-guards.md).
