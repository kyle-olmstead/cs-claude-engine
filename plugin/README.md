# CS-Claude Engine

A Customer Success operating system for your book of business. It reads the tools you already have connected to Claude, tells you which customers are at risk and which are ready to grow, and writes the plan and the first email for each one. You approve everything before it goes anywhere.

## What it does

- **Builds a picture of each account.** It pulls contract, usage, support, survey, call and contact data from your connectors into one Customer 360 document.
- **Scores health and explains the score.** Each account gets a score out of 100 with the reasons behind it, so you can see which factor moved it and by how much.
- **Finds the cause when an account is in trouble.** It names the most likely reason (a lost contact, stalled onboarding, reliability, doubt about value, a competitor) and the one step most likely to help.
- **Writes the plan.** Renewal plans with scenarios and dates, onboarding unblock plans, feature adoption plans and expansion briefs, each with a draft of the first email.
- **Prepares business reviews.** A one-page narrative, a slide-by-slide script, a value table where every number shows its source, and the pre-read.
- **Reports retention.** Net and gross revenue retention, churn, expansion pipeline and revenue per CSM, with the formulas written down.

Every plan and every customer email is edited by the bundled humanizer skill before you see it, so drafts read like a person wrote them.

## Skills

| Say this | Skill | You get |
|---|---|---|
| "set up the CS engine" | `cs-setup` | A check of which tools are connected and what each one adds |
| "review my book" | `book-review` | A ranked digest of every account that needs attention |
| "how is Contoso doing" | `customer-360` | The account, its health score and what is driving it |
| "Contoso went red" | `red-account-turnaround` | The cause, a 30-day plan and an executive outreach draft |
| "prep the Contoso renewal" | `renewal-defense` | Renewal scenarios, stakeholder asks, a dated plan and a kickoff draft |
| "Contoso onboarding is stuck" | `ttv-acceleration` | The blocker, an unblock plan and a check-in draft |
| "what is Contoso not using" | `feature-depth-audit` | Ranked feature recommendations and enablement drafts |
| "where can Contoso grow" | `expansion-whitespace` | Sized expansion plays, the likely sponsor and a discovery draft |
| "prep the Contoso business review" | `ebr-generator` | Narrative, slide script, value table and pre-read |
| "what is our NRR" | `retention-report` | Retention and capacity metrics with the arithmetic shown |

The eleventh skill, `humanizer`, runs inside the others.

## What it needs

A CRM connector is enough to start: HubSpot or Salesforce. Each extra connection sharpens the picture: a support desk, a call recorder, a survey tool, product analytics or a data warehouse, billing, contact enrichment, chat, email, calendar and documents. With a source missing, the engine says what it could not see and lowers its confidence. `CONNECTORS.md` lists which products fill each role.

## Tool maps

The engine reads each kind of tool by a generic rule. For 24 products there is also a map written for that product: which connector tools to call, how its records match the CRM account, each vendor field, and a setup check. The maps are in a companion plugin, `cs-engine-tool-maps`, because the two together are over the size the directory accepts in one plugin. Install it beside this one and run `cs-setup` again. Without it the engine works from the generic rules.

## What it reads, writes and runs

- **Runs:** nothing. This plugin contains no scripts, hooks or servers of its own. It is instructions, prompts, reference documents and two JSON schemas. Claude works the health score and the checks by hand from the written rules and shows the arithmetic.
- **Reads:** account data through the connectors you have already authorized in Claude, for the accounts in your book.
- **Writes to your working folder:** a `cs-engine/` folder holding each account's Customer 360, the actions and the drafts.
- **Writes to your tools:** only what you approve, one item at a time. That can be a CRM task or risk flag, a chat alert, a calendar hold, a saved document, or an email saved as a draft.
- **Never:** sends an email, changes a forecast, amount or stage, or proposes a price, discount or contract term.

Contact emails are stored as hashes in the working files. Nothing is sent to the author of this plugin.

## Privacy

[Privacy](PRIVACY.md): what the plugin reads, what it stores and where, and who processes the data.

## Limits

The health score is a reasoned default. Check it against your own renewals after a quarter and adjust the weights in `config/health_weights.json`. The default benchmarks, feature catalog and price book in `config/default_catalogs.json` are placeholders until you supply your own.

## The full repository

This folder is the script-free edition for Claude's plugin directory. The full project adds a Python scorer and validator, a scheduled server mode and dbt models for a data warehouse: https://github.com/kyle-olmstead/cs-claude-engine

## License

Apache 2.0. The bundled humanizer skill is [blader/humanizer](https://github.com/blader/humanizer) by Siqi Chen, under the MIT license in `skills/humanizer/LICENSE`.
