# 08. Vendor Evaluations

A solo practice can't afford to buy the wrong tool twice. Every recommendation followed the same framework, and each one was framed as a starting hypothesis for the attorney to decide on, with the cost of being wrong spelled out.

## Framework

```mermaid
flowchart TD
    A[Write requirements in the client's words] --> B[Hard filters:<br/>legal-industry fit, trust-account rules,<br/>data export, integration path to Airtable]
    B --> C[Shortlist 4 to 6]
    C --> D[Score: monthly cost at real volume,<br/>setup effort, integration depth,<br/>lock-in risk, solo-friendliness]
    D --> E{Can the attorney start small<br/>and upgrade later?}
    E -- Yes --> F[Recommend phased path]
    E -- No --> G[Recommend one pick + fallback]
    F & G --> H[List what to confirm<br/>in a free trial before paying]
```

**Checks I always run:**
- Does the attorney already pay for something that does this? (Reuse before buying.)
- Can the attorney get the data out if the practice leaves the tool?
- Does the integration actually return what we need, or only claim to? (See RCA-2.)
- What does it cost at the practice's real volume, not the advertised entry price?

---

## AI receptionist

**Need:** answer every call, take intake details for new clients, route existing clients, never give legal advice, log to Airtable.

| Option | Strength | Weakness |
|---|---|---|
| Phone system's native AI | No new vendor | Limited intake logic |
| AI plus human hybrid service | Human backup for emotional calls | Higher monthly cost per call |
| Developer-grade voice agent | Full control, deep Airtable integration | More build effort |

**Recommendation:** phased. Start with something live in days, learn the real call patterns, then move to a configurable AI receptionist.
**Outcome:** the firm moved to a dedicated AI receptionist with a natural voice and structured post-call summary emails. That retired two Zaps and the old phone-system integration.

Sample: [`samples/ai-receptionist-analysis.pdf`](../samples/ai-receptionist-analysis.pdf)

---

## Billing and timekeeping

**Need:** hourly, flat-fee, and mixed billing; trust (IOLTA) accounting with three-way reconciliation; payment links; no duplicate case management.

| Option | Notes |
|---|---|
| Payment processor's built-in billing | Free with existing processor; limited trust accounting |
| Billing-focused legal tool | Strong trust accounting, native payment integration, no case-management overlap |
| All-in-one practice platforms (3 evaluated) | Duplicate Airtable; higher cost; trust features gated to upper tiers |
| Accounting-first legal platform | Best if replacing general accounting too |

**Recommendation:** start with the free built-in billing for two or three months, then move to the billing-focused tool when trust accounting or Airtable sync becomes the bottleneck. Let the attorney feel the gap before paying to close it.

---

## File storage and the legacy-platform exit

| Option | Notes |
|---|---|
| Google Workspace + Airtable links | Already in use; cheapest; Drive folder per case linked from Airtable |
| Business cloud storage (2 evaluated) | Good, but another subscription |
| Legal document-management systems (2 evaluated) | Strong compliance features; expensive for a solo |

**Recommendation and outcome:** Google Workspace with a Drive folder per case, linked from Airtable. Included a document export plan for leaving the legacy platform (see [07](07-data-migration.md)).

---

## Client portal and practice dashboard

Evaluated Airtable-native portal builders, standalone portals, and a legal-specific case-status app on cost, Airtable sync, client login experience, and security.

**Outcome:** a dedicated client-onboarding portal created automatically from Airtable at retention, plus an internal practice dashboard built directly on Airtable data (see [`code/practice-dashboard/`](../code/practice-dashboard/)).

**Later finding:** when moving portal creation to an AI agent, the portal's MCP connector required a higher plan tier and only accepted OAuth from a short allowlist of AI apps. I documented both blockers and three options without committing the client to an upgrade (decision tree 7 in [04](04-decision-trees.md)).

---

## Estate-planning document software

**Need:** state-specific estate documents for State A and State B, client questionnaires, branding.

| Published plan | Monthly | Signup | First year |
|---|---:|---:|---:|
| Drafter | $79 | $399 | $1,347 |
| Planner | $115 | $699 | $2,079 |
| Professional | $134 | $899 | $2,507 |

**Recommendation:** Planner if clients fill questionnaires themselves; Drafter if the attorney enters everything; Professional only for advanced trusts. **Run the 7-day trial first**: the plan requires a one-year term with no refunds. Confirm state coverage and export or API options during the trial. Implementation estimate: 12 to 26 hours depending on integration path.

---

## Workshop registration to newsletter

**Need:** people who register for a free virtual workshop get added to the firm's newsletter.

**Recommendation:** Google Form → sheet → existing newsletter tool with a workshop tag. The attorney already had a lifetime subscription to an email-marketing tool, so no new purchase. Required explicit newsletter-consent language on the form before building.

---

## Personalized video

**Need:** a welcome video addressed to each new client by first name.

**Finding:** the vendor's Zapier action couldn't return completed videos. Their API with callbacks could. Confirmed there was no setup fee beyond normal video credits. See RCA-2 in [06](06-incident-root-cause-analyses.md).
