# Evals

These evals test the skill's rules, not its wording. They run automatically on every change to this repo.

The skill creates records in outside systems, so the evals use a small [reference implementation](reference_flow.py) of its steps. The outside services are fakes that count every call. That makes it possible to prove a step ran exactly once, or not at all.

## The scenarios

Each one recreates a situation that broke the old automation.

| Scenario | The rule it proves |
|---|---|
| New client | One contact, case, folder, portal and video. Status ends at Done. |
| Trigger fires twice | The second run finds the first run's work and creates nothing new |
| Sweep runs after the instant trigger | The safety net doesn't duplicate work already done |
| Instant trigger is missed | The sweep catches the client and sets everything up |
| Email is blank | Stop, mark Needs Attorney, name the missing field, call nothing outside |
| First name is only spaces | Whitespace counts as missing |
| Contact already exists | It gets reused, matched on email |
| Portal already exists | No second portal is created |
| Portal ID on file is unknown to the service | Flag it and stop. Never clear the field and retry. |
| Record isn't Retained | Nothing happens |

## Run them

```bash
python3 agent-spec/sample-skill/retained-client-setup/evals/run_evals.py
```

## Proving the evals can fail

A test that can't fail proves nothing. Removing the folder guard from the reference implementation makes the "trigger fires twice" scenario fail with `expected 1 folder, got 2`. Try it yourself by editing one guard in `reference_flow.py`.
