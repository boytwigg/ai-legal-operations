# Court-Form PDF Service

Fills 20 State 1 and State 2 family-court PDF forms from Airtable records. It ran as a small Flask service on Render, triggered by one Zap per form table; the AI-agent redesign runs the same modules directly.

## Flow

```
POST /generate  {secret, table_key, record_id}
  → verify shared secret
  → AirtableService.fetch_complete_form_data(table_key, record_id)
       fetch form record
       resolve linked case, petitioner, respondent, children
       fetch client intake records for the same case
       apply crossover fields (only where the court form is empty)
  → State 1: autofill_state1_divorce.generate_for_table(...)
    State 2: autofill_state2_forms.fill_pdf(...)
  → serve PDFs from short-lived storage, attach to the Airtable record
  → set status, email the PDFs to the attorney
```

## Files

| File | Purpose |
|---|---|
| `app.py` | Flask endpoints (`/health`, `/generate`, `/files/<id>`), secret check, temp file store with expiry, email delivery |
| `airtable_service.py` | `FORM_TABLES` registry, Airtable fetch and patch, linked-record resolution, State 1 and State 2 crossover logic, date, age, and name helpers |
| `autofill_state1_divorce.py` | State 1 field maps (PDF field name → Airtable field), checkbox and multi-form handling, property-statement special cases |
| `autofill_state2_forms.py` | State 2 form registry and field mappings, including repeating child rows |
| `state2_crossover_map.json`, `maps/crossover_map.json` | Which intake fields flow into which court-form fields |
| `maps/form_tables_index.json` | Field inventory per intake table |
| `Dockerfile`, `render.yaml`, `requirements.txt`, `.env.example` | Deployment |

## Design notes

- **Attorney edits win.** Crossover uses a `set_if_empty` rule. Intake data fills blanks; it never overwrites what the attorney typed on the court form.
- **Field maps are data.** Each PDF's fields are mapped in a dictionary keyed by the PDF's own field name, so a renamed Airtable field is a one-line change.
- **Transforms are centralized:** dates to `MM/DD/YYYY`, currency, checkbox states, age from date of birth, place-of-birth parsing, first and last name splits.
- **Partial failure is reported, not hidden.** Each form returns its own result (fields filled out of total, or an error). Good forms are still attached; errors come back in the response and the log, and the record stays in its review view instead of moving to PDF Generated.
- **Shared secret** on `/generate`; generated files are served from temporary storage for 10 minutes so Airtable can fetch them, then deleted.

## Not included

- Blank PDF templates. They are public court forms; download current versions from the State 1 and State 2 court websites and place them in `templates/state1/` and `templates/state2/`. Field names must match the maps.
- Any filled forms or client data.

Some State 1 map keys contain county names because they are the literal field names inside the public court PDFs.
