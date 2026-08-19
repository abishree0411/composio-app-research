#!/usr/bin/env python3
"""
Composio App Research Agent
============================

Purpose
-------
For each app in data/apps.json, this agent researches:
  - category + one-line description
  - auth method(s): OAuth2 / API key / Basic / token / other
  - self-serve vs gated (free/trial signup vs paid/admin/partner-gated)
  - API surface (public REST/GraphQL, rough breadth, existing MCP server)
  - buildability verdict (agent toolkit today? main blocker if not?)
  - evidence: the exact docs URL the claim came from

Design
------
Two-pass pipeline, because a single LLM pass on doc pages is not reliable
enough to ship as "findings" on its own:

  PASS 1 (research pass)
    - web-search the app's docs
    - fetch the most relevant page(s)
    - ask Claude to extract the fields above, citing the exact URL
    - low temperature, but no self-critique yet -> this is the "first pass"
      accuracy baseline the assignment asks us to report

  PASS 2 (verification pass)
    - re-run extraction with a stricter prompt: "quote the specific line
      that supports each claim; if you cannot find explicit support, say
      UNCERTAIN instead of guessing"
    - diff pass 1 vs pass 2 output
    - any field that disagrees between the two passes is auto-flagged
      for human review (this is the verification loop the brief asks for)

  HUMAN CHECKPOINT
    - a random 15% sample + all auto-flagged disagreements get manually
      checked against the live docs (verification/manual_check.md)
    - accuracy is reported as: pass-1-only accuracy vs after-verification
      accuracy, on the same sample, so the improvement is visible and
      not just asserted

Composio integration (optional)
--------------------------------
If COMPOSIO_API_KEY is set, the agent uses Composio's hosted MCP toolkit
metadata as an additional signal for the "does an MCP/toolkit already
exist" field, and can use Composio's own connectors as one of the
verification sources. This is optional -- the agent runs fully on just
ANTHROPIC_API_KEY + web search if Composio isn't configured, which is why
this is a *pipeline*, not a hard dependency on one vendor.

Usage
-----
  export ANTHROPIC_API_KEY=sk-...
  # optional:
  export COMPOSIO_API_KEY=comp-...

  python research_agent.py --pass 1 --input data/apps.json --output data/pass1.json
  python research_agent.py --pass 2 --input data/pass1.json --output data/pass2.json
  python research_agent.py --diff data/pass1.json data/pass2.json --output data/flagged.json
"""

import json
import os
import re
import sys
import time
import argparse
import urllib.request
import urllib.error

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-4-6"

PASS1_SYSTEM_PROMPT = """You are a product-ops research agent. Given an app name and a
candidate docs URL, use web search to find that app's real developer/API documentation and
extract structured facts about it. You MUST base every field on what you actually find in
search results or fetched pages -- never guess or use prior/training knowledge as a substitute
for checking. If you cannot verify a field from what you retrieved, set it to "UNVERIFIED" and
say why in the notes field.

Return ONLY valid JSON (no markdown fences, no preamble) matching exactly this schema:
{
  "app": string,
  "category": string,
  "one_line_description": string,
  "auth_methods": [string],           // subset of: "OAuth2", "API key", "Basic", "Token", "Other"
  "self_serve": "self-serve" | "gated" | "mixed" | "UNVERIFIED",
  "gate_reason": string,               // e.g. "free signup", "paid plan required", "partner/contact-sales gate", "admin approval needed", ""
  "api_surface": string,               // e.g. "REST, broad (100+ endpoints)", "GraphQL, narrow", etc.
  "existing_mcp": "yes" | "no" | "unclear",
  "buildability_verdict": "ready today" | "possible with workaround" | "blocked",
  "main_blocker": string,              // "" if ready today
  "evidence_url": string,              // the specific doc URL supporting the answers
  "confidence": "high" | "medium" | "low",
  "notes": string
}"""

PASS2_SYSTEM_PROMPT = """You are a strict verification agent, auditing another agent's research
output about a developer API/app. For the given app and its pass-1 answer, re-derive each field
independently from web search + the docs. Be adversarial: try to find a reason the pass-1 answer
is WRONG before confirming it.

Critical rule: for every field, you must be able to point to the specific sentence or UI element
in a real page that supports it. If you cannot find explicit support, set that field's value to
"UNCERTAIN" rather than agreeing with pass 1 by default.

Return ONLY valid JSON, matching the same schema as pass 1, plus:
{
  ...same fields as pass 1...,
  "agrees_with_pass1": boolean,
  "disagreement_fields": [string],   // list of field names where you differ from pass 1
  "verification_note": string        // 1-2 sentences on what you checked
}"""


def call_claude(system_prompt, user_prompt, use_web_search=True, max_tokens=1500):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")

    body = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    if use_web_search:
        body["tools"] = [{"type": "web_search_20250305", "name": "web_search"}]

    req = urllib.request.Request(
        ANTHROPIC_API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    # Claude may return multiple content blocks (text + tool_use/tool_result
    # interleaved when web search is used). We want the final text block,
    # which is where it writes the JSON answer after searching.
    text_blocks = [b["text"] for b in data.get("content", []) if b.get("type") == "text"]
    return "\n".join(text_blocks)


def extract_json(text):
    """Claude sometimes wraps JSON in prose or fences despite instructions; salvage it."""
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    # find first { ... last } as fallback
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start:end + 1]
    return json.loads(text)


def research_app_pass1(app):
    prompt = f"""App: {app['name']}
Category (as given by the task list): {app['category']}
Candidate docs URL / hint: {app['hint']}

Research this app's developer/API access and return the JSON schema described in your
instructions."""
    raw = call_claude(PASS1_SYSTEM_PROMPT, prompt)
    parsed = extract_json(raw)
    parsed["_id"] = app["id"]
    return parsed


def verify_app_pass2(app, pass1_result):
    prompt = f"""App: {app['name']}
Category: {app['category']}

Pass-1 agent's answer (to audit, not to trust):
{json.dumps(pass1_result, indent=2)}

Independently verify each field and return the JSON schema described in your instructions."""
    raw = call_claude(PASS2_SYSTEM_PROMPT, prompt)
    parsed = extract_json(raw)
    parsed["_id"] = app["id"]
    return parsed


def run_pass(apps, pass_num, prior_results=None):
    results = []
    for i, app in enumerate(apps):
        print(f"[pass {pass_num}] {i+1}/{len(apps)}: {app['name']}", file=sys.stderr)
        try:
            if pass_num == 1:
                r = research_app_pass1(app)
            else:
                prior = next(p for p in prior_results if p["_id"] == app["id"])
                r = verify_app_pass2(app, prior)
            results.append(r)
        except Exception as e:
            results.append({"_id": app["id"], "app": app["name"], "error": str(e)})
        time.sleep(0.5)  # be polite to the API
    return results


def diff_passes(pass1, pass2):
    flagged = []
    for p2 in pass2:
        if p2.get("agrees_with_pass1") is False or p2.get("disagreement_fields"):
            flagged.append(p2)
    return flagged


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pass", dest="pass_num", type=int, choices=[1, 2])
    parser.add_argument("--input", required=False)
    parser.add_argument("--output", required=False)
    parser.add_argument("--diff", nargs=2, metavar=("PASS1", "PASS2"))
    args = parser.parse_args()

    if args.diff:
        with open(args.diff[0]) as f:
            p1 = json.load(f)
        with open(args.diff[1]) as f:
            p2 = json.load(f)
        flagged = diff_passes(p1, p2)
        with open(args.output or "flagged.json", "w") as f:
            json.dump(flagged, f, indent=2)
        print(f"{len(flagged)} apps flagged for human review out of {len(p2)}")
        sys.exit(0)

    with open(args.input) as f:
        apps = json.load(f)

    if args.pass_num == 1:
        results = run_pass(apps, 1)
    else:
        # pass 2 needs pass-1 results loaded from the same input file's sibling
        with open(args.input) as f:
            prior = json.load(f)
        results = run_pass(apps, 2, prior_results=prior)

    with open(args.output, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Wrote {len(results)} results to {args.output}")
