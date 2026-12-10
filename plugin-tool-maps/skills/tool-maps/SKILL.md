---
name: tool-maps
description: >
  This skill should be used when a cs-engine skill (cs-setup, customer-360 or a playbook skill)
  needs the field map for a specific connected tool, or when the user asks "is there a map for
  [tool]", "how does the CS engine read [tool]" or "which tools have a map". It says where the
  per-tool field maps are and how to use them.
---

# Tool maps

Reference documents for the `cs-engine` plugin. Each one maps a single product to the Customer 360:
the connector tools to call, how to match its records to the CRM account, the vendor field for
each Customer 360 field, the vocabulary translations, a setup check, and the limits.

## Where the maps are

One file per tool in `${CLAUDE_PLUGIN_ROOT}/skills/tool-maps/references/`:

| Category | Tool | File |
|---|---|---|
| `~~cs platform` | Gainsight | `gainsight.md` |
| `~~support desk` | Intercom | `intercom.md` |
| `~~support desk` | Pylon | `pylon.md` |
| `~~support desk` | Zoho Desk | `zoho-desk.md` |
| `~~support desk` | HubSpot Service Hub | `hubspot-service-hub.md` |
| `~~conversation intelligence` | Fireflies | `fireflies.md` |
| `~~conversation intelligence` | Fathom | `fathom.md` |
| `~~product analytics` | Amplitude | `amplitude.md` |
| `~~product analytics` | Mixpanel | `mixpanel.md` |
| `~~product analytics` | Pendo | `pendo.md` |
| `~~product analytics` | PostHog | `posthog.md` |
| `~~data warehouse` | BigQuery | `bigquery.md` |
| `~~data warehouse` | Snowflake | `snowflake.md` |
| `~~data warehouse` | Databricks | `databricks.md` |
| `~~billing` | Stripe | `stripe.md` |
| `~~billing` | Chargebee | `chargebee.md` |
| `~~enrichment` | Apollo | `apollo.md` |
| `~~enrichment` | ZoomInfo | `zoominfo.md` |
| `~~chat` | Slack | `slack.md` |
| `~~email` | Gmail | `gmail.md` |
| `~~calendar` | Google Calendar | `google-calendar.md` |
| `~~documents` | Google Drive | `google-drive.md` |
| `~~documents` | Notion | `notion.md` |
| chat, email, calendar, documents | Microsoft 365 | `microsoft-365.md` |

## How to use a map

1. Read only the map for the tool the stack profile names for the block being filled. Do not
   read the whole folder.
2. The map wins over the generic rule in `cs-engine` where the two differ.
3. In setup, run the read under the map's "Setup check" and record the result in the stack
   profile with the wording the map gives.
4. A tool with no file here has no map: use the generic rule for its category.

## Names the maps use

The maps were written beside the `cs-engine` reference documents and name two of them without a
path. Both are in the `cs-engine` plugin, under its `customer-360` skill's `references/` folder:

- `field-sources.md`: the generic rule for every Customer 360 field.
- `playbook-protocol.md`: how an action is written, validated and approved.

If this session does not have `cs-engine`, say so: the maps describe how to fill a document that only
`cs-engine` builds.
