# Privacy

Last updated: November 30, 2026

This page describes how the CS-Claude Engine plugin (`cs-engine`) handles data. The plugin is published by Kyle Olmstead.

## What the author collects

Nothing. The plugin has no server, no analytics and no telemetry. It contains instructions, prompts, reference documents and two JSON schemas. No data about you, your company or your customers is sent to the author.

## What the plugin reads

When you run a skill, Claude reads account data through the connectors you have already authorized in Claude, such as your CRM, support desk, call recorder, survey tool, product analytics, billing, email, calendar and documents. That data can include personal data about your customers' employees: names, job titles, employers, activity dates, and things they wrote or said in tickets, surveys and calls.

The plugin reads only through connectors you have connected, with the access you gave them.

## What the plugin stores

Claude saves working files in a `cs-engine/` folder in your own working folder: a Customer 360 document for each account, the plans, and the email drafts. These files hold contact names and titles. Contact email addresses are stored as hashes, and the skills tell Claude to strip phone numbers and card or ID numbers from quoted text.

You control those files. Delete the folder to remove them.

## What the plugin writes to your tools

Only what you approve, one item at a time: a CRM task or field, a chat alert, a calendar hold, a saved document, or an email saved as a draft. The plugin does not send email.

## Who processes the data

Claude processes the data in your conversation under the terms and privacy policy of your own Claude plan with Anthropic. Each connector is covered by the terms of the service it connects to. The plugin sends data to no other service.

## Your responsibilities

You decide which connectors to connect and which accounts to analyze. You are responsible for having the right to process your customers' data this way under your own agreements and the laws that apply to you.

## Changes and contact

Changes to this page are recorded in the repository's history. For questions, open an issue at https://github.com/kyle-olmstead/cs-claude-engine/issues.
