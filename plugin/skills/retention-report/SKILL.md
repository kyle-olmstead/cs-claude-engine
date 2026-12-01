---
name: retention-report
description: >
  This skill should be used when the user says "what's our NRR", "GRR this quarter", "net
  revenue retention by segment", "logo vs dollar churn", "retention report", "churn
  concentration", "expansion pipeline velocity", "ARR per CSM", "retention cost", "LTV to CAC",
  "QBR completion rate", or asks any question about lagging retention or CS efficiency metrics.
  It computes the engine's retention and capacity metrics from the warehouse marts when
  connected, otherwise from CRM/billing records, using the exact formulas in the metrics
  taxonomy, and presents them with cohort definitions, caveats, and the decomposition
  (expansion, contraction, churn, new logos) so the numbers can be defended.
metadata:
  version: "1.1.0"
  playbook_id: "METRICS"
---

# Retention & efficiency report

Compute the lagging and capacity metrics from `${CLAUDE_PLUGIN_ROOT}/docs/02_METRICS_TAXONOMY.md` Parts A and D with the exact formulas there. Read the relevant section before computing so the cohort rules (start cohort = ARR > 0 at t0; new logos excluded from NRR/GRR; ramps tagged) are applied, and state them in the answer.

## Source order

1. `~~data warehouse` with `dbt/models/marts/mart_retention_nrr_grr.sql` built → query the mart for the period, window (`monthly` / `ttm`), and segment. This is authoritative; use it as-is.
2. `~~billing` subscription history → build two ARR snapshots (t0, t1) per account with segment, write them as JSON to the working folder, and apply the cohort formulas in `docs/02_METRICS_TAXONOMY.md` §A1 to §A3 to them, per segment.
3. `~~crm` ARR property history or closed-won/closed-lost renewal opportunities → same as 2 with reduced confidence; say that CRM-derived ARR is not a billing-grade number.

## Metrics and functions

| Ask | Formula (`docs/02_METRICS_TAXONOMY.md`) | Needs |
|---|---|---|
| NRR, GRR, logo churn, dollar churn, net dollar churn, churn concentration | §A1 to §A3 | ARR snapshots at t0 and t1 |
| Expansion pipeline velocity, coverage | §A4 | `~~crm` opportunities of type expansion/upsell/cross_sell, open + closed in 180d |
| ARR per CSM, balance index, over-capacity flags | §D1 | accounts with owner, ARR, segment, health band |
| CRC, CRC per $ retained, CRC ratio | §D2 | CS cost from the user (ask once; never guess headcount cost) |
| LTV:CAC | §D3 | gross margin and CAC from the user (ask once) |
| QBR/EBR completion velocity, ARR coverage | §D4 | due/completed dates from `~~crm` or `~~calendar`, ARR per account |

Compute each one by hand as section 5 of `${CLAUDE_PLUGIN_ROOT}/skills/customer-360/references/by-hand.md` describes, save the input JSON in `cs-engine/runs/<today>/`, and show the arithmetic.

## Output

1. Headline: the metric, the window, the segment, the number, one line each.
2. Decomposition table: start ARR, expansion, contraction, churn, end ARR, new-logo ARR (excluded), logos in cohort, churned logos.
3. Benchmarks from `docs/02_METRICS_TAXONOMY.md` Part E for the segment, with one sentence of interpretation (top quartile / median / below).
4. Caveats that apply: ramp-driven expansion included or excluded, FX, merged accounts, sample size for win rates (< 20 closed opps → low confidence), CRM-derived ARR.
5. Offer: save as a document in `~~documents`, or chart the trend inline when more than one period is available.

## Rules

- Write the report per `${CLAUDE_PLUGIN_ROOT}/skills/customer-360/references/writing-standard.md`, including its humanizer pass. The pass never touches a number, a formula or a cohort rule.
- Never annualize a monthly NRR with `^12`.
- GRR is capped at 100% by construction; if the data produces more, the cohort rule was broken: recompute.
- Do not invent cost, margin, or CAC inputs; ask once and remember the answer in the stack profile for this user.
