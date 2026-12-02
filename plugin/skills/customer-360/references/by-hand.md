# Scoring and checking by hand

This edition of the plugin ships no scripts. The scoring, validation and trigger rules that the
full repository runs in Python are written out here, and you apply them yourself. They are the
same rules, so follow them exactly and show the arithmetic.

Two things hold everywhere in this document:

- If the session can run code, you may write a short throwaway script to do the arithmetic. This
  document is the specification for it. Keep the script with the run's outputs.
- Say in "Details for the CSM" that the numbers were worked by hand, and add
  `health_scored_manually` to `data_quality_flags` on any document you score.

Some reference files mention paths under `src/`, `dbt/`, `scripts/` or `tests/` other than
`src/schemas/`. Those belong to the full repository at
https://github.com/kyle-olmstead/cs-claude-engine and are not part of this plugin. Wherever one
is named as the way to compute something, use this document instead.

## 1. Checking a Customer 360 document

Read `${CLAUDE_PLUGIN_ROOT}/src/schemas/customer_360.json` and check the document against it:

1. Every property the schema lists under `required`, at every level, is present.
2. Every value has the type the schema gives it. A field the schema allows to be `null` may be
   `null`; any other missing value is an error.
3. Every `enum` field holds one of the listed values, spelled the same way.
4. Dates are `YYYY-MM-DD` or a full ISO 8601 timestamp.
5. No property appears where the schema sets `additionalProperties: false`.

Fix each problem by its path (`relationship.stakeholders[2].persona`) and check again. Never fix
a missing value by inventing one: it becomes `null` plus a `data_quality_flags` entry.

## 2. The health score

Work in this order. All sub-scores run from 0 to 100, and "clamp" means limit to that range.

### 2.1 Weights

Read them from `${CLAUDE_PLUGIN_ROOT}/config/health_weights.json`. The defaults are adoption
0.25 and 0.15 each for engagement, support, sentiment, relationship and commercial.

### 2.2 The two interpolation rules

- **Linear** from `a → y1` to `b → y2`: `y1 + (x − a) × (y2 − y1) / (b − a)`, then limited to
  the range between `y1` and `y2`.
- **Piecewise** through a list of points: interpolate in a straight line between the two points
  the value falls between. Below the first point use the first value, above the last use the last.

A sub-score whose input is `null` or absent is missing. It is left out, never counted as 0.

### 2.3 Components

| Component | Sub-scores | How they combine |
|---|---|---|
| Adoption | `usage.dau_mau_30d`: linear 0.05 → 0, 0.40 → 100. `usage.feature_depth_30d`: × 100, clamped. `usage.seat_utilization`: linear 0.30 → 0, 0.90 → 100. | Plain average of the sub-scores present. |
| Engagement | `usage.days_since_last_login`: piecewise (0, 100), (14, 50), (30, 0). Engaged contacts, the number of `relationship.stakeholders[]` with `engagements_90d` above 0: piecewise (0, 0), (1, 20), (2, 50), (3, 75), (4, 100); missing when the stakeholder list is empty. `relationship.exec_sponsor_engaged_180d`: true 100, false 0. | Weighted 0.4, 0.3, 0.3. |
| Support | Open P1 and P2 tickets, counted from `support.open_tickets[]`: piecewise (0, 100), (1, 60), (2, 20); missing when `open_tickets` is `null`, and 0 tickets when it is `[]`. `support.tickets_per_100_seats_30d`: linear 2 → 100, 10 → 0. `support.avg_csat_90d`: `(csat − 1) / 4 × 100`, clamped. `support.median_first_response_hours_90d`: linear 4 → 100, 48 → 0. | Plain average of the sub-scores present. |
| Sentiment | `sentiment.latest_nps`: `(nps + 100) / 2`, clamped. `sentiment.nps_trend`: `improving` 100, `worsening` 0, any other value 50. `sentiment.transcript_sentiment_30d`: `(s + 1) / 2 × 100`, clamped. | Weighted 0.5, 0.1, 0.4. |
| Relationship | `relationship.champion.status`: `active` 100, `at_risk` 50, `none` 30, `departed` 0. `relationship.multithreading_depth`: piecewise (0, 0), (1, 20), (2, 50), (3, 75), (4, 100). `relationship.days_since_last_csm_touch`: linear 14 → 100, 45 → 0. | Weighted 0.5, 0.3, 0.2. |
| Commercial | `contract.days_to_renewal`: piecewise (0, 40), (30, 60), (90, 80), (180, 100). `contract.payment_days_past_due`, taken as 0 when absent: piecewise (0, 100), (30, 60), (60, 0). | Plain average of the sub-scores present, minus 30 when `contract.contraction_flag_90d` is true, then clamped. |

For a weighted component with a missing sub-score, divide by the sum of the weights that are
present: `Σ(sub-score × weight) / Σ(weights present)`.

### 2.4 Observed components and coverage

A component with no sub-scores at all is unobserved. Leave it out.

- `observed weight` = the sum of the weights of the observed components.
- `coverage` = observed weight ÷ the sum of all six weights.
- Each observed component's `effective_weight` = its weight ÷ observed weight.
- Each `contribution` = its score × its effective weight. An unobserved component contributes 0.
- `raw_weighted_sum` = the sum of the contributions.

### 2.5 Trend adjustment

Take the prior value from `health.raw_weighted_sum_30d_ago`, or from `health.score_30d_ago` when
that is absent. With neither, the adjustment is 0 and the flag `health_history_missing` applies.

`trend_adjustment = (raw_weighted_sum − prior) × 0.25`, limited to between −8 and +8.

### 2.6 Score, caps and band

`score = raw_weighted_sum + trend_adjustment`, clamped to 0 to 100. Then apply every cap whose
condition holds. A cap can only lower the score.

| Rule name | Condition | Cap |
|---|---|---|
| `champion_departed_no_replacement` | `relationship.champion.status` is `departed` and `replacement_identified` is not true | 60 |
| `payment_past_due_over_60d` | `contract.payment_days_past_due` is above 60 | 50 |
| `open_p1_older_than_5d` | any open ticket with priority `P1` and `age_days` above 5 | 65 |
| `utilization_under_20pct_60d_on_50k_plus` | `usage.seat_utilization` and `usage.seat_utilization_90d_ago` are both below 0.20 and `contract.arr` is above 50,000 | 55 |

Band: `green` at 75 and above, `yellow` from 50, `red` below 50. When coverage is under 0.60 the
band is `insufficient_data` whatever the score, and you add the flag
`health_coverage_<coverage as a percent>_below_60%_floor`.

### 2.7 Writing it back

Set these in the document's `health` block: `score` and `raw_weighted_sum` to two decimals,
`band`, `coverage`, `trend_adjustment`, `overrides_applied` as a list of `{rule, cap}`, and
`components` as one entry per component with `name`, `normalized`, `weight`,
`effective_weight`, `observed`, `contribution`, `raw_inputs` and a one-line `explanation`. Leave
`score_30d_ago` as it was.

If `health.mart_score` came from a warehouse and differs from your score by more than 0.5, report
the difference. Do not average the two.

### 2.8 Worked example

The bundled sample, `${CLAUDE_PLUGIN_ROOT}/examples/sample_customer_360.json`, scores like this.
Use it to check your method before scoring a real account.

| Component | Sub-scores | Score | × effective weight | Contribution |
|---|---|---|---|---|
| Adoption | DAU/MAU 0.36 → 88.6; depth 0.5 → 50; utilization 0.81 → 85 | 74.5 | 0.25 | 18.63 |
| Engagement | last login 0 days → 100; 4 engaged contacts → 100; executive engaged → 100 | 100.0 | 0.15 | 15.00 |
| Commercial | 95 days to renewal → 81.1; nothing past due → 100 | 90.6 | 0.15 | 13.58 |
| Support | 1 open P1 or P2 → 60; 1.2 tickets per 100 seats → 100; CSAT 4.4 → 85; first response 3.1 hours → 100 | 86.2 | 0.15 | 12.94 |
| Sentiment | NPS 20 → 60; trend stable → 50; transcript sentiment 0.3 → 65 | 61.0 | 0.15 | 9.15 |
| Relationship | champion departed → 0; depth 2 → 50; CSM touch 9 days ago → 100 | 35.0 | 0.15 | 5.25 |

The contributions sum to 74.55. The prior score was 79.4, so the trend adjustment is
`(74.55 − 79.4) × 0.25 = −1.2`, giving 73.3. The champion left with no replacement, which caps
the score at 60. Coverage is 100%, so the result is **60, yellow**.

## 3. Checking a playbook action

Run these five checks in order on every action before showing it. Fix what fails and check again.

**Schema.** Check the action against `${CLAUDE_PLUGIN_ROOT}/src/schemas/playbook_action.json`
the same way as in section 1.

**Evidence.** For each `evidence[]` entry, follow `source_path` into the Customer 360
(`relationship.stakeholders[2].enrichment.current_employer`: keys separated by dots, list
positions in brackets, counted from 0).

- A path that does not exist is unresolved. Up to two unresolved paths are tolerated. Three or
  more fail the action.
- When the entry claims a `value` and the document holds a single value there, the two must
  match. Numbers match within 1%. Text matches ignoring case and surrounding spaces. A number
  written as text (`"$240,000"`) is compared as a number. A real path with a wrong value fails
  the action: remove the claim or correct it from the document.

**Recipients.** Every communication's `recipient_contact_id` must be a `contact_id` in
`relationship.stakeholders[]`. The action fails if that person has `left_company_at` set or
`enrichment.employer_matches_account` is false. Every id in `cc_contact_ids` must also be a
stakeholder.

**Commercial terms.** Read the subject and body of every communication. The action fails if either
quotes a price, offers a discount, free product or a waived fee, or makes a guarantee or a promise
of an outcome. Remove the sentence. Pricing and concessions belong to the person who owns the
contract.

**Policy floors.** Apply each of these, and record every change you make in
`data_quality_flags` as `policy: <what changed>`. Never alter free text to satisfy a floor.

- Every communication has `requires_human_approval: true`.
- Every action of type `sales_handoff`, `opportunity_suggestion` or `support_escalation` needs
  approval.
- A CRM write to `opportunity.stage`, `opportunity.amount`, `opportunity.close_date`,
  `opportunity.probability`, `account.renewal_probability`, `account.forecast_category`,
  `account.arr` or `account.contract_value` needs approval.
- A CRM write to any field outside this list needs approval and is manual only:
  `account.cse_risk_tier`, `account.expansion_candidate`, `account.onboarding_risk_tier`,
  `account.cse_external_id`, `account.cse_last_playbook`, `cadence.last_ebr_prepared_at`,
  `opportunity.cse_scenario`, `contact.cse_persona`, `contact.cse_champion_status`,
  `task.title`, `task.due_date`, `task.body`, and the forecast fields in the line above.
- When `confidence` is below 0.55, the priority becomes `P3`.

## 4. Which playbooks apply to an account

The score is usable when `health.band` is not `insufficient_data`. A missing value never
satisfies a condition unless the rule says so.

| Playbook | Priority | Cooldown | Fires when |
|---|---|---|---|
| `PB-RET-01` | P0 | 14 days | Any of: band is `red`; the score is usable and fell 15 points or more against `health.score_30d_ago`; the champion departed with no replacement identified; an open `P1` ticket is older than 5 days; the score is usable, renewal is 120 days away or less and the score is below 65; `sentiment.ecri` is 60 or more. |
| `PB-RET-02` | P0 | 30 days | Renewal is 120 days away or less, and any of: band is `yellow`; `usage.seat_utilization` is below 0.50; `contract.contraction_flag_90d` is true. |
| `PB-ADP-01` | P1 | 7 days | `lifecycle.stage` is `onboarding`, no value milestone is reached, `data_quality_flags` does not contain `value_milestones_unmapped`, and `lifecycle.days_since_term_start` is above the `ttv_p75_days` benchmark. |
| `PB-ADP-02` | P1 | 21 days | Band is not `red`, renewal is more than 120 days away or unknown, and either `usage.feature_depth_30d` is at or below the `feature_depth_green_median` benchmark minus 0.15, or `usage.utilization_drift_90d` is −0.10 or lower. |
| `PB-CAD-01` | P2 | 60 days | `cadence.next_ebr_due_at` is 0 to 30 days after `as_of_date`; or renewal is 180 days away or less, no business review was completed in the last two quarters, and `cadence.ebr_cadence` is not `none`. |
| `PB-EXP-01` | P3 | 30 days | Segment is `smb` or `digital`, band is not `red`, the score is usable, and any of: utilization is 0.85 or more; `usage.feature_gate_hits_14d[]` hits total 3 or more; `usage.pql_score` is 70 or more; `usage.dau_mau_30d` is 0.35 or more. |
| `PB-EXP-02` | P3 | 45 days | Segment is `enterprise` or `mid_market`, band is `green`, utilization is 0.80 or more, renewal is more than 60 days away or unknown, there is no open opportunity of type `expansion`, `upsell` or `cross_sell`, and either `whitespace` lists unowned modules or business units, or gate hits total 3 or more, or utilization is 1.0 or more. |

Benchmarks come from the document's `benchmarks` block, then from the account's segment in
`${CLAUDE_PLUGIN_ROOT}/config/default_catalogs.json`.

After finding what fires, apply these in order:

1. Drop any playbook listed in `account.cse_opt_out_playbooks[]`.
2. If a P0 playbook fired, drop the P3 playbooks. Retention comes before expansion.
3. If `PB-RET-01` fired, drop `PB-RET-02`. The turnaround includes the renewal plan.
4. For each one left, look in `actions_last_30d[]` for an action with the same `playbook_id`
   and `status: open` that was emitted fewer days ago than the cooldown. If there is one, do not
   open a second action: emit a `signal_update` on the open one. An open action whose
   `emitted_at` cannot be read counts as inside the cooldown.

## 5. Retention, capacity and risk metrics

Net and gross revenue retention, churn, pipeline velocity, revenue per CSM, retention cost,
LTV:CAC and review completion are defined with their formulas in
`${CLAUDE_PLUGIN_ROOT}/docs/02_METRICS_TAXONOMY.md` Parts A and D. The risk of losing a key
contact (ECRI) is in §C2 of the same file. Read the section, apply the formula to the inputs,
and show each step: the inputs, the formula with the numbers in it, and the result.

## 6. Default catalogs

`${CLAUDE_PLUGIN_ROOT}/config/default_catalogs.json` holds the defaults a playbook uses when the
user has not supplied their own: `benchmarks` by segment, `value_milestones`,
`feature_catalog`, `pricing` and `roi_inputs`. Every value in it is a placeholder. Say so
whenever one is used, and never quote one to a customer.
