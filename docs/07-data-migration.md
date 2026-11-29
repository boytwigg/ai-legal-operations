# 07. Data and Document Migration

## Scope

Move a solo practice off a legacy cloud case-management platform:

| Data | Volume | Destination |
|---|---|---|
| Contacts | 844 | Airtable Manage: Contacts |
| Matters | 31 | Airtable Manage: Cases |
| Billing records | 25 | Airtable Manage: Invoices |
| Documents | 1,064 files across 14 matters (3-year window) | Google Drive, linked from each Airtable case |

## Approach

```mermaid
flowchart LR
    A[Inventory via API<br/>paginate all pages] --> B[Map legacy fields<br/>to Airtable schema]
    B --> C[Clean and standardize<br/>names, types, dates]
    C --> D[Batch import<br/>10 records per request,<br/>5 req/sec limit]
    D --> E[Match imported matters<br/>to cases]
    E --> F[Download documents<br/>per matter, with manifest]
    F --> G[Upload to one Drive folder<br/>per matter]
    G --> H[Link folder URL on case<br/>read-then-write]
    H --> I[Reconcile counts<br/>file by file]
```

### Records
- Pulled contacts, matters, and bills through the legacy platform's API with full pagination.
- Wrote a field mapping, standardized values to Airtable's select options, and imported in batches that respect Airtable's limits.
- Matched imported matters to case records and verified counts after import.

### Documents
- Inventoried every document updated in the last three years (about 1,030 at inventory time; 1,064 files once multi-version items were downloaded).
- Downloaded per matter with a manifest file listing every expected filename, so gaps could be found later.
- Uploaded to one Drive folder per matter.
- Added each folder's URL to its Airtable case.

## The safe-write problem

Airtable's `PUT` replaces the whole record, and some of the tooling at the time only supported `PUT`. A naive update would have cleared every other field on the case. The linker procedure:

1. `GET` the full record.
2. Drop computed fields (formulas, lookups, rollups, last-modified) that can't be written.
3. Add the Drive URL.
4. `PUT` back every writable field plus the new one.

Later work used `PATCH` (partial update) wherever available, which removes the risk entirely. Rule: prefer `PATCH`; if you must `PUT`, read first.

## Reconciliation

| Check | Result |
|---|---|
| Exported files | 1,064 |
| Unique filenames in Drive | 1,062 |
| Unresolved | 2: one filename/path encoding failure, one discrepancy under investigation |
| Duplicate-name uploads | 60, concentrated in four matters (retry side effects) |
| Non-file items | 1 folder-type item that isn't a document |

I reported the migration as **not 100% complete** until the two files were resolved and the duplicates reviewed, even though every matter folder existed and was linked. Deleting duplicates was left to the attorney's approval.

## Folder structure cleanup

Uploads had landed as 14 loose folders in the root of the attorney's Drive. With approval, I:

1. Created **Client Matter Files → Migrated from Legacy** as one archive.
2. Moved all 14 matter folders into it without renaming or deleting anything.
3. Verified every Airtable folder link still opened (Drive IDs don't change on move).
4. Granted editor access to the builder's account on the parent folder and verified it inherited down to a matter folder.

## Lessons

- Write a manifest at export time. Without one, "is anything missing?" has no answer.
- Count unique filenames, not file objects. Retries create duplicates that inflate the total and hide the real gaps.
- Say "almost done" when it's almost done.
