# Lifecycle Audit Scripts

Small TypeScript scripts used during the controlled end-to-end audit (see [docs/05](../../docs/05-testing-and-audit-method.md)). They run in a Tasklet sandbox with Bun and call Airtable and Gmail through authenticated connections via `invokeTool`.

| Script | Role in the audit |
|---|---|
| `lifecycle-audit-baseline.ts` | Snapshot every lead, pipeline record, contact, and case tied to the controlled test email before the staff action |
| `poll-lifecycle-v6-post-retained.ts` | After Stage = Retained, poll every 10 seconds for up to about 5 minutes until exactly one case with a portal ID exists; save the state for comparison |
| `search-lifecycle-audit-emails.ts` | Search both mailboxes for welcome emails in the audit window to prove exactly one was sent |
| `audit-grow-manage-launchbay.ts` | Cross-base report: every retained client, whether a case exists, and whether it has a portal ID. Paginates and backs off on rate limits |
| `portal_gaps.ts` | Recent cases with no portal ID, showing whether the cause is a missing name or email |

Patterns worth noting:

- Read-only by default. The scripts observe; the live workflows do the work.
- Results are saved as JSON so before and after states can be diffed.
- Lookups use the source record ID and controlled email, never a client name.
