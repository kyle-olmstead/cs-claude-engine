# CS-Claude Engine tool maps

The per-tool field maps for the [CS-Claude Engine](https://github.com/kyle-olmstead/cs-claude-engine) plugin, `cs-engine`. Install this plugin beside `cs-engine`. On its own it does nothing: it holds reference documents that `cs-engine` reads when it builds a Customer 360.

## What it adds

`cs-engine` works from generic rules for each kind of tool: a support desk, a call recorder, product analytics, billing and so on. A map replaces the generic rule with the specifics of one product:

- which of the connector's tools to call, and which it does not offer
- how to match the tool's records to the CRM account
- which vendor field fills each Customer 360 field, and the flag to set when it is missing
- how the vendor's priorities, statuses and stages translate
- a setup check that confirms the map in your workspace
- the limits worth knowing before you trust a number

## Tools covered

| Role | Tools |
|---|---|
| CS platform | Gainsight |
| Support desk | Intercom, Pylon, Zoho Desk, HubSpot Service Hub |
| Call recorder | Fireflies, Fathom |
| Product analytics | Amplitude, Mixpanel, Pendo, PostHog |
| Data warehouse | BigQuery, Snowflake, Databricks |
| Billing | Stripe, Chargebee |
| Enrichment | Apollo.io, ZoomInfo |
| Chat, email, calendar, documents | Slack, Gmail, Google Calendar, Google Drive, Notion, Microsoft 365 |

Each map was written from the vendor's documentation. The setup check in `cs-engine` is what confirms it against your own account.

## How it is used

Run `cs-setup` in `cs-engine` after installing both plugins. For every connected tool that has a map here, setup runs the map's check and records the result. From then on `customer-360` reads the map for that tool in place of the generic rule.

The one skill in this plugin, `tool-maps`, tells Claude where each map is.

## What it reads, writes and runs

- **Runs:** nothing. This plugin has no scripts, hooks or servers. It is Markdown.
- **Reads and writes:** nothing by itself. `cs-engine` does the reading, through connectors you have authorized, and writes only what you approve.

## Why it is a separate plugin

The maps are large, and the two parts together are over the size the plugin directory accepts in one plugin. Nothing else differs: the maps here are the same files as `skills/customer-360/references/tools/` in the full repository.

## Privacy

[Privacy](PRIVACY.md).

## License

Apache 2.0.
