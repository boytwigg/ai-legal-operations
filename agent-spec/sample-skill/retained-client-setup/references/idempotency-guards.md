# Idempotency guards

Every step checks a specific field before it acts. If the check shows the work is already done, the step skips. This is how six outside services produce exactly one of everything, even when a trigger fires twice.

| Step | Skip if | Write back after |
|---|---|---|
| Contact | A contact with this email exists | Contact link on the case |
| Case | A case with this pipeline record ID exists | Pipeline record ID on the case |
| Document folder | The case has a folder link | Folder link on the case |
| Portal | The case has a portal project ID | Portal project ID on the case |
| Welcome video | A video generation ID exists | Generation ID, then video URL on callback |
| Welcome email | The video URL was already written | Sent once, when the URL is first written |

## Why the write-back matters

A guard only works if the result is saved before anything else can run. Each step writes its ID back as soon as the outside service confirms. A second trigger arriving a moment later then sees the ID and skips.

## When a guard and reality disagree

If a field says the work is done but the outside service has no record of it, stop and flag it. Don't clear the field and retry. That's how duplicates get made. See the root-cause write-ups in [docs/06](../../../../docs/06-incident-root-cause-analyses.md).
