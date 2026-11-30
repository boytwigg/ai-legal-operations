# Sample skill

The [full agent spec](../OPERATIONS_AGENT_SPEC.md) covers twelve responsibilities in one document, written for an agent to read at the start of a thread.

This folder shows how one of those responsibilities becomes a standalone skill. It's a trimmed, generic version written for this repo. Vendor names, field names and production details are left out.

```
retained-client-setup/
├── SKILL.md                         Trigger, steps, tracking and rules
├── references/
│   └── idempotency-guards.md        What each step checks before it acts
└── evals/                           Scenarios that try to break the rules
```

## Why split the spec into skills

- **Each skill can be tested on its own.** A change to closing logic can't break client setup.
- **The trigger description does the routing.** The agent picks the right skill from the event or the question.
- **The guard checklist lives next to the logic.** It's the part most likely to prevent a real-world mess, so it gets its own file.
- **Each skill gets its own evals.** The [scenarios](retained-client-setup/evals/) run on every change and prove one client gets exactly one of everything.
