# Code

Reference implementations from the engagement. Identifiers (Airtable base, table, field, and record IDs; connection IDs; URLs; emails) are replaced with `*_REDACTED_*` placeholders, so the code shows structure and logic and will not run against anything as published.

| Folder | Language | What it shows |
|---|---|---|
| [`court-forms/`](court-forms/) | Python (Flask, PyMuPDF) | Filling Missouri and Illinois court PDFs from Airtable, with linked-record resolution and crossover data from client intake forms |
| [`audit-scripts/`](audit-scripts/) | TypeScript (Bun) | Scripts used for the controlled end-to-end lifecycle audit: baselines, polling for artifacts, gap reports |
| [`practice-dashboard/`](practice-dashboard/) | React + TypeScript | Internal dashboard reading live Airtable data: case pipeline, deadlines, tasks, billing |
