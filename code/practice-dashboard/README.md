# Practice Dashboard

A React dashboard built for the attorney on top of live Airtable data. Five tabs: Overview, Cases (pipeline by stage), Deadlines, Tasks, and Billing.

- `utils/airtable.ts` fetches only the fields each view needs, paginates, and maps records to typed objects in `types.ts`.
- Components in `components/` handle one tab each.
- It ran as a Tasklet app, so data calls go through the platform's authenticated connection instead of a browser-held API key.

Identifiers are redacted; it won't run as published. `bundle.js` and build artifacts are excluded.
