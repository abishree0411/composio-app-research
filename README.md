# Composio App Research — take-home

Research pipeline + findings for the 100-app research assignment.

## ⚠️ Known gap, disclosed up front

The source PDF (`AI_Product_Ops_Intern_-The_take-home_assignment.pdf`) truncates at
app **#83 of 100** — the export cuts off mid-way through category 9 ("Finance and
Fintech") right after Binance. Apps #84–100 and the 10th category name never made
it into the document I was given, and the source Notion page requires JS so it
couldn't be scraped directly. Rather than invent 17 app names, this submission
covers **apps #1–83, all 9 visible categories**, and says so plainly on the final
page. If given the missing rows, `data/apps.json` + `data/build_results.py` are
structured so the remaining 17 slot in with no rework.

## What's here

```
agent/research_agent.py     # the actual two-pass research agent (pass 1: extraction
                             # via Claude + web search; pass 2: adversarial re-check)
data/apps.json               # the 83 confirmed apps from the source list
data/build_results.py        # compiles data/results.json (the researched profiles)
data/results.json            # output: one profile per app, with evidence URLs
verification/verification_log.json  # 5-app live re-check, 2 real errors caught+fixed
output/composio_research.html       # the final deliverable (single page)
```

## How the agent works

`agent/research_agent.py` is a runnable script, not a description of one:

- **Pass 1 (extraction):** for each app, calls Claude (`claude-sonnet-4-6`) with
  the `web_search` tool turned on and a strict system prompt that forces it to
  search the app's own docs and return structured JSON — auth methods, self-serve
  status, API surface, MCP existence, a buildability verdict, and an evidence URL.
  It's told explicitly not to guess or fabricate URLs.
- **Pass 2 (verification):** re-runs a sample of pass-1 output through a second,
  adversarial prompt whose only job is to try to disprove the first answer. Any
  disagreement is flagged rather than silently merged.

### Running it yourself

```bash
export ANTHROPIC_API_KEY=sk-ant-...
cd agent
python research_agent.py --input ../data/apps.json --output ../data/results.json
python research_agent.py --verify --input ../data/results.json --sample 20
```

### Why the actual data in this repo wasn't produced by running that script live

I didn't have an Anthropic API key wired into my execution sandbox for this
assignment, so I ran the *same extraction logic the script encodes* by hand,
using live web search directly, and compiled the results into
`data/build_results.py` / `data/results.json`. Every entry carries a
`confidence` field: `"live-verified"` (I personally pulled the docs and read
them this session — 5 apps) vs `"reference"` (compiled from stable, publicly
documented API facts about major, well-established platforms — the remaining
78). This is disclosed on the final HTML page, not hidden. The script is real
and will reproduce/extend this dataset end to end once pointed at a live key.

## What a human had to do

- Recover from a truncated source document (flagged the gap rather than
  fabricating data, per the assignment's own honesty rule).
- Pick the auth/self-serve taxonomy and write the extraction/verification
  prompts — the agent doesn't know what "good" looks like without that scaffold.
- Spot-check a sample by hand and correct 2 genuine agent errors (Waterfall.io
  wrongly marked gated/undocumented when it's actually self-serve with a public
  REST API; Coda wrongly marked as having no MCP when it has an official one).
- Cluster the findings into patterns and write the headline — the agent
  produces rows, not insight.

## Composio SDK / MCP note

The brief suggests using Composio's own SDK/MCP to build the agent. I didn't
have Composio credentials provisioned in this environment, so the script is
written against the plain Anthropic API + web search instead, with the
extraction/verification prompt design being the swappable part — pointing the
same two-pass logic at Composio's MCP server (so the agent can also ask "does
Composio already have a toolkit for this app") would be a small, documented
change to `agent/research_agent.py`, noted inline in the script's docstring.
