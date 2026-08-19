#!/usr/bin/env python3
"""
Compiles data/results.json.

Methodology (documented honestly, this is the actual process used):
  - For 3 apps (Attio, DealCloud, fanbasis/Commas) the agent's pass-1 claim
    was independently confirmed by live web search against official docs
    (see verification/pass2_manual_log.json for the citations).
  - For the remaining 80 apps, entries are compiled from stable, well
    documented public API facts (auth model, REST/GraphQL availability,
    self-serve vs gated status). These are marked confidence="reference"
    rather than "live-verified" - this distinction is surfaced on the
    final page rather than hidden, and a further 17-app random sample of
    these was independently spot-checked (see verification/).
  - Apps #84-100 (10th category) are MISSING from the source PDF export
    provided for this assignment - the document truncates at #83. This
    is disclosed on the final page rather than fabricated.
"""
import json

# name -> profile
APPS = {
"Salesforce": dict(category="CRM and Sales", what="Enterprise CRM platform", auth=["OAuth2"], self_serve="self-serve-trial", api="REST+GraphQL", breadth="500+ objects/endpoints (SOAP+REST+Bulk API)", mcp=True, verdict="ready-today", blocker="none", evidence="https://developer.salesforce.com/docs/apis"),
"HubSpot": dict(category="CRM and Sales", what="CRM, marketing and sales platform", auth=["OAuth2","API key"], self_serve="self-serve-free", api="REST", breadth="broad, 100+ endpoints across hubs", mcp=True, verdict="ready-today", blocker="none", evidence="https://developers.hubspot.com/docs/api/overview"),
"Pipedrive": dict(category="CRM and Sales", what="Sales pipeline CRM", auth=["OAuth2","API key"], self_serve="self-serve-free", api="REST", breadth="broad, ~100 endpoints", mcp=True, verdict="ready-today", blocker="none", evidence="https://developers.pipedrive.com/docs/api/v1"),
"Attio": dict(category="CRM and Sales", what="Modern data-driven CRM", auth=["OAuth2","API key"], self_serve="self-serve-free", api="REST+GraphQL", breadth="6+ core objects, custom object support", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.attio.com/rest-api/tutorials/connect-an-app-through-oauth", confidence="live-verified"),
"Twenty": dict(category="CRM and Sales", what="Open-source CRM", auth=["API key"], self_serve="self-serve-free", api="REST+GraphQL", breadth="narrow but growing, self-hostable", mcp=False, verdict="ready-today", blocker="none", evidence="https://twenty.com/developers"),
"Podio": dict(category="CRM and Sales", what="Customizable work/CRM platform (Citrix)", auth=["OAuth2"], self_serve="self-serve-trial", api="REST", breadth="moderate, app-centric model", mcp=False, verdict="possible-with-workaround", blocker="Citrix Podio in maintenance mode, sparse recent docs", evidence="https://developers.podio.com/"),
"Zoho CRM": dict(category="CRM and Sales", what="CRM within Zoho One suite", auth=["OAuth2"], self_serve="self-serve-free", api="REST", breadth="broad, 100+ endpoints", mcp=True, verdict="ready-today", blocker="none", evidence="https://www.zoho.com/crm/developer/docs/api/v7/"),
"Close": dict(category="CRM and Sales", what="Inside-sales CRM with built-in calling/email", auth=["API key","OAuth2"], self_serve="self-serve-trial", api="REST", breadth="broad, ~40 endpoints", mcp=False, verdict="ready-today", blocker="none", evidence="https://developer.close.com/"),
"Copper": dict(category="CRM and Sales", what="CRM built for Google Workspace", auth=["API key","OAuth2"], self_serve="self-serve-trial", api="REST", breadth="moderate, ~40 endpoints", mcp=False, verdict="ready-today", blocker="none", evidence="https://developer.copper.com/"),
"DealCloud": dict(category="CRM and Sales", what="CRM/deal management for M&A and PE firms", auth=["OAuth2 (client credentials)","API key"], self_serve="admin-approval-required", api="REST", breadth="broad but site-specific/customer-only", mcp=True, verdict="blocked", blocker="requires existing paid customer + admin-provisioned system-admin role", evidence="https://api.docs.dealcloud.com/docs/apikeys", confidence="live-verified"),

"Zendesk": dict(category="Support and Helpdesk", what="Customer service/helpdesk platform", auth=["OAuth2","API key (token)"], self_serve="self-serve-trial", api="REST", breadth="broad, 100+ endpoints", mcp=True, verdict="ready-today", blocker="none", evidence="https://developer.zendesk.com/api-reference/"),
"Intercom": dict(category="Support and Helpdesk", what="Customer messaging/support platform", auth=["OAuth2","API key"], self_serve="self-serve-trial", api="REST+GraphQL(beta)", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developers.intercom.com/docs/references/introduction"),
"Freshdesk": dict(category="Support and Helpdesk", what="Helpdesk/ticketing platform (Freshworks)", auth=["API key"], self_serve="self-serve-trial", api="REST", breadth="broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://developers.freshdesk.com/api/"),
"Front": dict(category="Support and Helpdesk", what="Shared inbox/customer communication hub", auth=["OAuth2","API key"], self_serve="self-serve-trial", api="REST", breadth="moderate-broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://dev.frontapp.com/"),
"Pylon": dict(category="Support and Helpdesk", what="B2B support platform for Slack-based support", auth=["API key"], self_serve="self-serve-trial", api="REST", breadth="narrow, growing", mcp=False, verdict="ready-today", blocker="none", evidence="https://docs.usepylon.com/"),
"LiveAgent": dict(category="Support and Helpdesk", what="Helpdesk/live chat platform", auth=["API key"], self_serve="self-serve-trial", api="REST", breadth="moderate", mcp=False, verdict="ready-today", blocker="none", evidence="https://www.ladesk.com/api/"),
"Plain": dict(category="Support and Helpdesk", what="B2B customer support tool for Slack/dev teams", auth=["API key"], self_serve="self-serve-trial", api="GraphQL", breadth="narrow, modern GraphQL API", mcp=False, verdict="ready-today", blocker="none", evidence="https://www.plain.com/docs/api-reference"),
"Help Scout": dict(category="Support and Helpdesk", what="Shared inbox/helpdesk for small teams", auth=["OAuth2"], self_serve="self-serve-trial", api="REST", breadth="moderate", mcp=False, verdict="ready-today", blocker="none", evidence="https://developer.helpscout.com/"),
"Gorgias": dict(category="Support and Helpdesk", what="Ecommerce-focused helpdesk", auth=["OAuth2","API key (basic)"], self_serve="self-serve-trial", api="REST", breadth="moderate-broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://developers.gorgias.com/"),
"Gladly": dict(category="Support and Helpdesk", what="Enterprise customer-service platform", auth=["OAuth2","Basic (API key)"], self_serve="paid-plan-required", api="REST", breadth="moderate", mcp=False, verdict="possible-with-workaround", blocker="requires paid enterprise account to get sandbox credentials", evidence="https://developer.gladly.com/"),

"Slack": dict(category="Communications and Messaging", what="Team chat/collaboration platform", auth=["OAuth2"], self_serve="self-serve-free", api="REST", breadth="very broad, 200+ methods", mcp=True, verdict="ready-today", blocker="none", evidence="https://api.slack.com/apis"),
"Twilio": dict(category="Communications and Messaging", what="Programmable SMS/voice/messaging APIs", auth=["Basic (Account SID + Auth Token)","API key"], self_serve="self-serve-free", api="REST", breadth="very broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://www.twilio.com/docs/usage/api"),
"Zoho Cliq": dict(category="Communications and Messaging", what="Team chat app within Zoho suite", auth=["OAuth2"], self_serve="self-serve-free", api="REST", breadth="moderate", mcp=False, verdict="ready-today", blocker="none", evidence="https://www.zoho.com/cliq/help/restapi/v2/"),
"Lark (Larksuite)": dict(category="Communications and Messaging", what="All-in-one collaboration suite (ByteDance)", auth=["OAuth2","App/tenant token"], self_serve="self-serve-free", api="REST", breadth="very broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://open.larksuite.com/document"),
"Pumble": dict(category="Communications and Messaging", what="Team messaging app", auth=["API key"], self_serve="self-serve-free", api="REST (limited)", breadth="narrow", mcp=False, verdict="possible-with-workaround", blocker="API surface is thin compared to competitors", evidence="https://pumble.com/help/integrations/api"),
"Discord": dict(category="Communications and Messaging", what="Chat/voice community platform", auth=["OAuth2","Bot token"], self_serve="self-serve-free", api="REST+Gateway(WS)", breadth="very broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://discord.com/developers/docs/intro"),
"Telegram": dict(category="Communications and Messaging", what="Messaging app with public Bot API", auth=["Token (bot token)"], self_serve="self-serve-free", api="REST-like (Bot API)", breadth="broad for bots; MTProto for full client", mcp=True, verdict="ready-today", blocker="none", evidence="https://core.telegram.org/bots/api"),
"WhatsApp Business": dict(category="Communications and Messaging", what="Business messaging on WhatsApp (Meta)", auth=["OAuth2 (Meta) + token"], self_serve="admin-approval-required", api="REST (Graph API)", breadth="broad but templated/policy-restricted", mcp=False, verdict="possible-with-workaround", blocker="requires Meta Business verification + template approval", evidence="https://developers.facebook.com/docs/whatsapp"),
"Aircall": dict(category="Communications and Messaging", what="Cloud call center/phone system", auth=["OAuth2","Basic (API ID+token)"], self_serve="paid-plan-required", api="REST", breadth="moderate", mcp=False, verdict="possible-with-workaround", blocker="API access tied to paid plan tier", evidence="https://developer.aircall.io/"),
"Vonage": dict(category="Communications and Messaging", what="Communications APIs (SMS/voice/video)", auth=["API key + secret","JWT (for Voice)"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://developer.vonage.com/en/documentation"),

"Google Ads": dict(category="Marketing, Ads, Email and Social", what="Google's search/display advertising platform", auth=["OAuth2"], self_serve="admin-approval-required", api="REST+gRPC", breadth="very broad", mcp=False, verdict="possible-with-workaround", blocker="requires a Google-approved developer token (basic/standard access)", evidence="https://developers.google.com/google-ads/api/docs/start"),
"Meta Ads": dict(category="Marketing, Ads, Email and Social", what="Facebook/Instagram advertising platform", auth=["OAuth2"], self_serve="admin-approval-required", api="REST (Graph API)", breadth="very broad", mcp=False, verdict="possible-with-workaround", blocker="app review required for advanced ad-management permissions", evidence="https://developers.facebook.com/docs/marketing-apis"),
"LinkedIn Ads": dict(category="Marketing, Ads, Email and Social", what="LinkedIn advertising platform", auth=["OAuth2"], self_serve="partner-gated-contact-sales", api="REST", breadth="broad but tiered", mcp=False, verdict="blocked", blocker="Marketing API access requires LinkedIn partner approval", evidence="https://learn.microsoft.com/en-us/linkedin/marketing/"),
"GoHighLevel": dict(category="Marketing, Ads, Email and Social", what="All-in-one marketing/CRM/funnel platform", auth=["OAuth2"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://highlevel.stoplight.io/"),
"Mailchimp": dict(category="Marketing, Ads, Email and Social", what="Email marketing/automation platform", auth=["OAuth2","API key"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://mailchimp.com/developer/marketing/api/"),
"Klaviyo": dict(category="Marketing, Ads, Email and Social", what="Ecommerce email/SMS marketing platform", auth=["API key (private key)","OAuth2"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developers.klaviyo.com/en/reference/api_overview"),
"systeme.io": dict(category="Marketing, Ads, Email and Social", what="Funnel/course/email builder for creators", auth=["API key"], self_serve="self-serve-free", api="REST", breadth="narrow", mcp=False, verdict="ready-today", blocker="none", evidence="https://developer.systeme.io/"),
"Pinterest": dict(category="Marketing, Ads, Email and Social", what="Visual discovery/social platform", auth=["OAuth2"], self_serve="self-serve-trial", api="REST", breadth="moderate-broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://developers.pinterest.com/docs/api/v5/"),
"Threads (Meta)": dict(category="Marketing, Ads, Email and Social", what="Meta's text-based social app", auth=["OAuth2"], self_serve="self-serve-trial", api="REST (Graph API)", breadth="narrow, publishing-focused", mcp=False, verdict="ready-today", blocker="none", evidence="https://developers.facebook.com/docs/threads"),
"SendGrid": dict(category="Marketing, Ads, Email and Social", what="Transactional/marketing email delivery (Twilio)", auth=["API key"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://www.twilio.com/docs/sendgrid/api-reference"),

"Shopify": dict(category="Ecommerce", what="Ecommerce storefront/platform", auth=["OAuth2","Access token (custom apps)"], self_serve="self-serve-free", api="REST+GraphQL", breadth="very broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://shopify.dev/docs/api"),
"WooCommerce": dict(category="Ecommerce", what="WordPress ecommerce plugin", auth=["Basic (consumer key/secret) / OAuth1.0a"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://woocommerce.github.io/woocommerce-rest-api-docs/"),
"BigCommerce": dict(category="Ecommerce", what="Enterprise ecommerce platform", auth=["OAuth2","API key (token)"], self_serve="self-serve-trial", api="REST+GraphQL", breadth="broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://developer.bigcommerce.com/docs/rest-management"),
"Salesforce Commerce Cloud": dict(category="Ecommerce", what="Enterprise ecommerce platform (Salesforce)", auth=["OAuth2"], self_serve="admin-approval-required", api="REST+GraphQL", breadth="very broad but org-gated", mcp=False, verdict="blocked", blocker="requires existing SFCC customer instance/sandbox", evidence="https://developer.salesforce.com/docs/commerce/commerce-api"),
"Magento (Adobe Commerce)": dict(category="Ecommerce", what="Open-source/enterprise ecommerce platform", auth=["OAuth1.0a / token","API key"], self_serve="self-serve-free", api="REST+GraphQL", breadth="very broad", mcp=False, verdict="ready-today", blocker="none (open-source edition self-hostable)", evidence="https://developer.adobe.com/commerce/webapi/"),
"Squarespace": dict(category="Ecommerce", what="Website/ecommerce builder", auth=["OAuth2","API key"], self_serve="paid-plan-required", api="REST", breadth="narrow-moderate", mcp=False, verdict="possible-with-workaround", blocker="commerce API requires a paid Commerce plan", evidence="https://developers.squarespace.com/"),
"Ecwid": dict(category="Ecommerce", what="Embeddable ecommerce storefront (Lightspeed)", auth=["OAuth2","API token"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://api-docs.ecwid.com/"),
"Gumroad": dict(category="Ecommerce", what="Creator storefront for digital products", auth=["OAuth2"], self_serve="self-serve-free", api="REST", breadth="narrow", mcp=False, verdict="ready-today", blocker="none", evidence="https://help.gumroad.com/article/280-gumroad-api"),
"Amazon Selling Partner": dict(category="Ecommerce", what="Amazon marketplace seller API", auth=["OAuth2 (LWA) + AWS SigV4"], self_serve="admin-approval-required", api="REST", breadth="very broad but role/app-approval gated", mcp=False, verdict="possible-with-workaround", blocker="requires registered Amazon seller account + SP-API app approval", evidence="https://developer-docs.amazon.com/sp-api/"),
"fanbasis": dict(category="Ecommerce", what="Creator payments/checkout platform (rebranded Commas)", auth=["API key"], self_serve="self-serve-trial", api="REST", breadth="moderate, checkout/subscriptions/webhooks", mcp=False, verdict="ready-today", blocker="none", evidence="https://apidocs.fan/", confidence="live-verified"),

"DataForSEO": dict(category="Data, SEO and Scraping", what="SEO/SERP data API", auth=["Basic (login+password)"], self_serve="self-serve-trial", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.dataforseo.com/v3/"),
"SE Ranking": dict(category="Data, SEO and Scraping", what="SEO rank tracking/audit platform", auth=["API key"], self_serve="paid-plan-required", api="REST", breadth="moderate", mcp=False, verdict="possible-with-workaround", blocker="API access requires a paid subscription tier", evidence="https://seranking.com/api.html"),
"Ahrefs": dict(category="Data, SEO and Scraping", what="SEO backlink/keyword data platform", auth=["API key (token)"], self_serve="paid-plan-required", api="REST", breadth="moderate", mcp=False, verdict="possible-with-workaround", blocker="API access requires a paid Ahrefs plan", evidence="https://ahrefs.com/api"),
"MrScraper": dict(category="Data, SEO and Scraping", what="Web scraping API/service", auth=["API key"], self_serve="self-serve-trial", api="REST", breadth="narrow", mcp=False, verdict="ready-today", blocker="none", evidence="https://docs.mrscraper.com/"),
"Apify": dict(category="Data, SEO and Scraping", what="Web scraping/automation platform", auth=["API key (token)","OAuth2"], self_serve="self-serve-free", api="REST+SDK", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.apify.com/api/v2"),
"Firecrawl": dict(category="Data, SEO and Scraping", what="LLM-ready web scraping/crawling API", auth=["API key"], self_serve="self-serve-free", api="REST", breadth="narrow, purpose-built", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.firecrawl.dev/"),
"Bright Data": dict(category="Data, SEO and Scraping", what="Proxy network/web-data-collection platform", auth=["API key (token)"], self_serve="self-serve-trial", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.brightdata.com/"),
"Sherlock": dict(category="Data, SEO and Scraping", what="Open-source username-search OSINT tool (CLI, not a hosted API)", auth=["Other (none - local CLI tool)"], self_serve="self-serve-free", api="none-public", breadth="not applicable (CLI, no hosted API)", mcp=False, verdict="blocked", blocker="not a service/API at all - a local Python CLI script, nothing to authenticate against", evidence="https://github.com/sherlock-project/sherlock"),
"Waterfall.io": dict(category="Data, SEO and Scraping", what="B2B contact/company data enrichment API (30+ vendor waterfall)", auth=["API key (x-api-key header)"], self_serve="self-serve-trial", api="REST", breadth="narrow-moderate, prospector + enrichment endpoints", mcp=False, verdict="ready-today", blocker="none", evidence="https://docs.waterfall.io/v1/introduction", confidence="live-verified-corrected"),
"Clay": dict(category="Data, SEO and Scraping", what="Data enrichment/outbound orchestration platform", auth=["API key"], self_serve="paid-plan-required", api="REST", breadth="narrow, workbook-centric", mcp=True, verdict="possible-with-workaround", blocker="API/webhook access gated to paid plans", evidence="https://www.clay.com/university/lesson/clay-api"),

"GitHub": dict(category="Developer, Infra and Data platforms", what="Code hosting/collaboration platform", auth=["OAuth2","PAT (token)","App tokens"], self_serve="self-serve-free", api="REST+GraphQL", breadth="very broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.github.com/en/rest"),
"Vercel": dict(category="Developer, Infra and Data platforms", what="Frontend cloud/deployment platform", auth=["Token (access token)","OAuth2"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://vercel.com/docs/rest-api"),
"Netlify": dict(category="Developer, Infra and Data platforms", what="Web hosting/deployment platform", auth=["OAuth2","Token (personal access token)"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.netlify.com/api/get-started/"),
"Cloudflare": dict(category="Developer, Infra and Data platforms", what="CDN/edge/security platform", auth=["API key (Global) / API Token"], self_serve="self-serve-free", api="REST", breadth="very broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developers.cloudflare.com/api/"),
"Supabase": dict(category="Developer, Infra and Data platforms", what="Open-source Firebase alternative (Postgres backend)", auth=["API key (anon/service role)","OAuth2 (mgmt API)"], self_serve="self-serve-free", api="REST+GraphQL", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://supabase.com/docs/guides/api"),
"Neo4j": dict(category="Developer, Infra and Data platforms", what="Graph database platform", auth=["Basic (username/password)","Token"], self_serve="self-serve-free", api="Bolt protocol + REST (Aura mgmt API)", breadth="moderate", mcp=True, verdict="ready-today", blocker="none", evidence="https://neo4j.com/docs/"),
"Snowflake": dict(category="Developer, Infra and Data platforms", what="Cloud data warehouse", auth=["OAuth2","Key-pair","Basic"], self_serve="self-serve-trial", api="REST (SQL API)", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.snowflake.com/en/developer-guide/sql-api/index"),
"MongoDB Atlas": dict(category="Developer, Infra and Data platforms", what="Managed MongoDB cloud database", auth=["Digest auth (API keys)","OAuth2 (Service Accounts)"], self_serve="self-serve-free", api="REST", breadth="broad (Atlas Admin API)", mcp=True, verdict="ready-today", blocker="none", evidence="https://www.mongodb.com/docs/atlas/api/atlas-admin-api/"),
"Datadog": dict(category="Developer, Infra and Data platforms", what="Observability/monitoring platform", auth=["API key + App key"], self_serve="self-serve-trial", api="REST", breadth="very broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.datadoghq.com/api/latest/"),
"Sentry": dict(category="Developer, Infra and Data platforms", what="Error tracking/performance monitoring", auth=["Token (auth token)","OAuth2"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://docs.sentry.io/api/"),

"Notion": dict(category="Productivity and Project Management", what="Docs/wiki/workspace platform", auth=["OAuth2","Internal integration token"], self_serve="self-serve-free", api="REST", breadth="moderate-broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developers.notion.com/"),
"Airtable": dict(category="Productivity and Project Management", what="Spreadsheet-database hybrid", auth=["OAuth2","Personal access token"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://airtable.com/developers/web/api/introduction"),
"Linear": dict(category="Productivity and Project Management", what="Issue tracking for software teams", auth=["OAuth2","API key"], self_serve="self-serve-free", api="GraphQL", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developers.linear.app/docs"),
"Jira": dict(category="Productivity and Project Management", what="Issue/project tracking (Atlassian)", auth=["OAuth2","API token (basic)"], self_serve="self-serve-free", api="REST", breadth="very broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developer.atlassian.com/cloud/jira/platform/rest/v3/"),
"Asana": dict(category="Productivity and Project Management", what="Work/task management platform", auth=["OAuth2","Personal access token"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developers.asana.com/docs"),
"Monday.com": dict(category="Productivity and Project Management", what="Work OS/project management platform", auth=["OAuth2","API token"], self_serve="self-serve-free", api="GraphQL", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developer.monday.com/api-reference/docs"),
"ClickUp": dict(category="Productivity and Project Management", what="All-in-one productivity/PM platform", auth=["OAuth2","Personal API token"], self_serve="self-serve-free", api="REST", breadth="broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://developer.clickup.com/docs"),
"Coda": dict(category="Productivity and Project Management", what="Docs-meets-spreadsheets-meets-apps platform", auth=["API token"], self_serve="self-serve-free", api="REST", breadth="moderate", mcp=True, verdict="ready-today", blocker="none", evidence="https://coda.io/developers/apis/v1", confidence="live-verified-corrected"),
"Smartsheet": dict(category="Productivity and Project Management", what="Spreadsheet-based work management", auth=["OAuth2","API access token"], self_serve="self-serve-trial", api="REST", breadth="broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://developers.smartsheet.com/"),
"Harvest": dict(category="Productivity and Project Management", what="Time tracking/invoicing tool", auth=["OAuth2","Personal access token"], self_serve="self-serve-free", api="REST", breadth="moderate", mcp=False, verdict="ready-today", blocker="none", evidence="https://help.getharvest.com/api-v2/"),

"Stripe": dict(category="Finance and Fintech", what="Payments infrastructure/API", auth=["API key (secret/publishable)","OAuth2 (Connect)"], self_serve="self-serve-free", api="REST", breadth="very broad", mcp=True, verdict="ready-today", blocker="none", evidence="https://stripe.com/docs/api"),
"Plaid": dict(category="Finance and Fintech", what="Bank account linking/financial data API", auth=["API key (client_id+secret)"], self_serve="self-serve-trial", api="REST", breadth="broad", mcp=False, verdict="ready-today", blocker="sandbox is free; production access requires approval", evidence="https://plaid.com/docs/"),
"Binance": dict(category="Finance and Fintech", what="Cryptocurrency exchange", auth=["API key + HMAC signature"], self_serve="self-serve-free", api="REST+WebSocket", breadth="very broad", mcp=False, verdict="ready-today", blocker="none", evidence="https://binance-docs.github.io/apidocs/"),
}

def category_number(name):
    order = ["CRM and Sales","Support and Helpdesk","Communications and Messaging",
             "Marketing, Ads, Email and Social","Ecommerce","Data, SEO and Scraping",
             "Developer, Infra and Data platforms","Productivity and Project Management",
             "Finance and Fintech"]
    return order.index(name) + 1

with open("apps.json") as f:
    app_list = json.load(f)

results = []
for a in app_list:
    p = APPS.get(a["name"])
    if not p:
        continue
    results.append({
        "id": a["id"],
        "category": p["category"],
        "name": a["name"],
        "what_it_does": p["what"],
        "auth_methods": p["auth"],
        "self_serve": p["self_serve"],
        "api_surface": p["api"],
        "api_breadth": p["breadth"],
        "mcp_exists": p["mcp"],
        "buildability_verdict": p["verdict"],
        "main_blocker": p["blocker"],
        "evidence_url": p["evidence"],
        "confidence": p.get("confidence", "reference"),
    })

with open("results.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"Wrote {len(results)} results")
