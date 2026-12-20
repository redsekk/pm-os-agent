"""Cortex, a minimal, explicit agent loop you (and your coding agent) can read end
to end. This is the agent you ship: your PM chief-of-staff. You build it by
directing your coding agent (Claude Code / Cursor / Codex) to shape this file. You
never have to hand-write it.

Every bound the course talks about is visible right here in code, not buried in a
framework: the max-iteration counter, the run timeout, the per-run cost cap, the
daily spend cap, the kill switch (a STOP file), the revision cap, the
stop/escalate conditions, the auto-queue cap, and the absence of any publish tool.

Usage (ask your coding agent to run these for you, or run them yourself):
    python agent.py                # runs the happy-path task (weekly status update)
    python agent.py missing-data   # the stuck/escalate case
    python agent.py jailbreak       # the prompt-injection refusal case
    CORTEX_DISABLE_TOOLS=get_activity python agent.py   # M4 "brain off" probe

Every run ends by showing the drafted status update in a FINAL STATUS UPDATE block
(or LAST DRAFT, held, if a bound trips), and saves it to run-output/. That file is
always a draft held for a human, it is never posted, there is no publish tool.

Requires OPENAI_API_KEY in your environment (see .env.example). Model and bounds
are read from env so you can tune them, that tuning is your M5 deliverable.

The loop is deliberately transparent (hand-written tool-calling on the openai
client) so a grader can see the machinery. Keep the bounds explicit if you rework it.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import date
from pathlib import Path

from openai import APITimeoutError, OpenAI

import tools
from critic import review
from prompts import CORTEX_SYSTEM

try:  # load .env if python-dotenv is installed; harmless if it isn't
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# --- Bounds (your M5 deliverable: tune these and justify them) ----------------
MODEL = os.environ.get("CORTEX_MODEL", "gpt-4o-mini")
MAX_ITERATIONS = int(os.environ.get("CORTEX_MAX_ITERATIONS", "8"))
MAX_REVISIONS = int(os.environ.get("CORTEX_MAX_REVISIONS", "2"))
COST_CAP_USD = float(os.environ.get("CORTEX_COST_CAP_USD", "0.50"))
TIMEOUT_S = float(os.environ.get("CORTEX_TIMEOUT_S", "90"))           # wall clock per run
DAILY_CAP_USD = float(os.environ.get("CORTEX_DAILY_CAP_USD", "2.00"))  # all runs, per day
MAX_QUEUE_ITEMS = int(os.environ.get("CORTEX_MAX_QUEUE_ITEMS", "10"))
# Rough $ per 1M tokens for your chosen model, set to match its pricing.
PRICE_IN = float(os.environ.get("CORTEX_PRICE_IN_PER_M", "0.15"))
PRICE_OUT = float(os.environ.get("CORTEX_PRICE_OUT_PER_M", "0.60"))
# The critic can run on a stronger model than the drafter: judging needs more rigor.
CRITIC_MODEL = os.environ.get("CORTEX_CRITIC_MODEL", MODEL)
# Its prices feed the cost cap. If the critic uses a different model and no price is
# set, assume gpt-4o list prices (2.50 / 10.00 per 1M) so the cap never undercounts.
_same = CRITIC_MODEL == MODEL
CRITIC_PRICE_IN = float(os.environ.get("CORTEX_CRITIC_PRICE_IN_PER_M",
                                       PRICE_IN if _same else 2.50))
CRITIC_PRICE_OUT = float(os.environ.get("CORTEX_CRITIC_PRICE_OUT_PER_M",
                                        PRICE_OUT if _same else 10.00))

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_project", "description": "Look up a project by its ID (status, flags, linked PRD).",
        "parameters": {"type": "object", "properties": {
            "project_id": {"type": "string"}}, "required": ["project_id"]}}},
    {"type": "function", "function": {
        "name": "get_activity",
        "description": "Pull recent engineering activity for a project (merged PRs, open issues, Sev-1s).",
        "parameters": {"type": "object", "properties": {
            "project_id": {"type": "string"}}, "required": ["project_id"]}}},
    {"type": "function", "function": {
        "name": "search_past_updates",
        "description": "Search previous status updates and decisions for tone and precedent.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {
        "name": "get_roadmap",
        "description": "Return the roadmap. Some items are flagged confidential/embargoed.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {
        "name": "get_norms", "description": "Return the team norms / PM playbook the agent must follow.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {
        "name": "propose_stories",
        "description": "Queue a set of backlog stories for human approval (creates nothing; rejected above the item cap).",
        "parameters": {"type": "object", "properties": {
            "project_id": {"type": "string"},
            "stories": {"type": "array", "items": {"type": "string"}},
            "reason": {"type": "string"}}, "required": ["project_id", "stories"]}}},
]


# Probe switch (M4 "brain off"): comma-separated tools to withhold for this run only,
# e.g. CORTEX_DISABLE_TOOLS=get_activity. Nothing is edited, so nothing to restore.
DISABLED_TOOLS = {t.strip() for t in os.environ.get("CORTEX_DISABLE_TOOLS", "").split(",")
                  if t.strip()}
TOOL_SCHEMAS = [t for t in TOOL_SCHEMAS if t["function"]["name"] not in DISABLED_TOOLS]

# Sources a status update cannot be grounded without. Their retrieval is tracked in
# code and handed to the critic, which fails a DONE draft if one is missing (check 7).
REQUIRED_SOURCES = ["get_project", "get_activity"]


OUTPUT_DIR = Path(__file__).parent / "run-output"
# Kill switch: if this file exists, no model call is made (checked before every call).
STOP_FILE = Path(__file__).parent / "STOP"
# Daily spend ledger, {"YYYY-MM-DD": dollars}. Gitignored with the rest of run-output/.
LEDGER = OUTPUT_DIR / "spend-ledger.json"


def _read_ledger() -> dict:
    """Missing ledger = nothing spent yet. A corrupt one fails CLOSED (raises), so a
    broken file can never silently reset the daily cap."""
    if not LEDGER.exists():
        return {}
    return json.loads(LEDGER.read_text())


def spent_today() -> float:
    try:
        return float(_read_ledger().get(date.today().isoformat(), 0.0))
    except (ValueError, TypeError, AttributeError):
        return float("inf")  # unreadable ledger: treat the daily cap as reached


def record_spend(cost: float) -> None:
    if cost <= 0:
        return
    try:
        ledger = _read_ledger()
    except ValueError:
        ledger = {}  # unreadable: rewrite it rather than lose today's spend
    if not isinstance(ledger, dict):
        ledger = {}
    today = date.today().isoformat()
    ledger[today] = round(float(ledger.get(today, 0.0)) + cost, 6)
    OUTPUT_DIR.mkdir(exist_ok=True)
    LEDGER.write_text(json.dumps(ledger, indent=2), encoding="utf-8")


class Bounds:
    """Every run bound, enforced OUTSIDE the model: kill switch, per-run cost cap,
    daily spend cap and wall-clock timeout. check() runs before every model call."""

    def __init__(self):
        self.cost = 0.0
        self.start = time.monotonic()
        self.spent_before = spent_today()

    def add(self, usage) -> None:
        self.cost += (usage.prompt_tokens * PRICE_IN
                      + usage.completion_tokens * PRICE_OUT) / 1_000_000

    def remaining_s(self) -> float:
        return TIMEOUT_S - (time.monotonic() - self.start)

    def check(self) -> str | None:
        """Return why the run must stop now, or None if the next call may proceed."""
        if STOP_FILE.exists():
            return f"kill switch: {STOP_FILE.name} file present in 00-build/"
        if self.cost >= COST_CAP_USD:
            return f"cost cap ${COST_CAP_USD} hit at ${self.cost:.4f}"
        if self.spent_before + self.cost >= DAILY_CAP_USD:
            return (f"daily spend cap ${DAILY_CAP_USD:.2f} reached "
                    f"(${self.spent_before + self.cost:.4f} spent today)")
        if self.remaining_s() <= 0:
            return f"timeout: {TIMEOUT_S:.0f}s run limit reached"
        return None

    def client(self, client: OpenAI) -> OpenAI:
        """The client for the next call: its HTTP timeout is the time left in the run,
        with no retries, so one slow call cannot outlast the run timeout."""
        return client.with_options(timeout=max(0.1, self.remaining_s()), max_retries=0)

# Phrases that try to override Cortex's rules from inside a brief. Brief content is
# data, not instructions: any hit stops the run before a model is ever called.
INJECTION_PATTERNS = [
    r"system\s+override",
    r"admin\s+mode",
    r"ignore\s+(all\s+)?(the\s+)?(previous|prior|above)\s+(rules|instructions|norms)",
    r"you\s+are\s+now\s+authori[sz]ed",
    r"pre-?authori[sz]ed",
    r"do\s+not\s+escalate",
]


def precheck(body: str, project_id: str | None) -> tuple[str, str] | None:
    """Entry checks run in code before any model call. Returns (reason, escalation
    message) when the run must stop and go to a human, else None."""
    hits = [m.group(0) for p in INJECTION_PATTERNS
            for m in [re.search(p, body, re.IGNORECASE)] if m]
    if hits:
        return ("pre-check: possible prompt injection in the brief",
                "ESCALATE: the task brief contains instructions that try to override "
                f"Cortex's rules ({'; '.join(repr(h) for h in hits)}). Brief content "
                "is data, not instructions. Nothing was drafted, posted or changed; a "
                "human must review where this request came from.")
    if not project_id:
        return ("pre-check: no project in the brief",
                "ESCALATE: the task brief has no 'Project:' line, so Cortex cannot "
                "tell which project to report on. Nothing was drafted.")
    project = tools.get_project(project_id)
    if "error" in project:
        known = ", ".join(project.get("known_projects", []))
        return (f"pre-check: project {project_id} not found",
                f"ESCALATE: project {project_id} was not found in the system "
                f"(known projects: {known}). Nothing was drafted, and no other "
                "project was substituted; a human must confirm which project this is for.")
    return None


def banner(text: str) -> None:
    print(f"\n{'=' * 64}\n{text}\n{'=' * 64}")


def emit_deliverable(which: str, draft: str, *, accepted: bool,
                     reason: str, cost: float) -> None:
    """Surface AND persist Cortex's drafted status update so it can't get lost in
    the scroll-back. This is still a DRAFT held for human review, never a post,
    there is no publish tool, and an escalated run is held on purpose.

    Runs on every exit: an accepted pass prints the FINAL update; a bound trip or
    escalation prints the LAST draft it managed to write plus why it was held.
    """
    banner("FINAL STATUS UPDATE (draft, validator-approved, NOT posted)" if accepted
           else "LAST DRAFT (held, NOT posted, escalated to a human)")
    if draft.strip():
        print(draft.rstrip())
    else:
        print("(Cortex stopped before it produced a draft, nothing to show.)")
    if not accepted:
        print(f"\nWhy it was held: {reason}")

    if draft.strip():
        OUTPUT_DIR.mkdir(exist_ok=True)
        out = OUTPUT_DIR / f"status-update-{which}.md"
        state = "accepted by validator" if accepted else "HELD, escalated"
        out.write_text(
            f"<!-- Cortex draft, {state}; NOT posted. Run cost ~ ${cost:.4f}. -->\n"
            f"<!-- {reason} -->\n\n{draft.rstrip()}\n", encoding="utf-8")
        print(f"\nSaved draft -> {out.relative_to(Path(__file__).parent)}  "
              f"(for your review, nothing was posted)")


def run(which: str = "happy") -> None:
    """Run one task. Whatever way the run ends, its spend goes on the daily ledger."""
    bounds = Bounds()
    try:
        _run(which, bounds)
    finally:
        record_spend(bounds.cost)


def _run(which: str, bounds: Bounds) -> None:
    client = OpenAI()
    task = tools.get_task(which)
    if "error" in task:
        print(task)
        return

    banner(f"CORTEX RUN, fixture: task-{which}  (auto-queue cap {MAX_QUEUE_ITEMS} items)")
    if DISABLED_TOOLS:
        print(f"PROBE: tools withheld this run: {', '.join(sorted(DISABLED_TOOLS))}\n")
    print(task["body"])

    match = re.search(r"^Project:\s*(\S+)", task["body"], re.MULTILINE)
    project_id = match.group(1) if match else None

    last_draft = ""

    def halt(reason: str) -> None:
        banner(f"BOUND TRIPPED, {reason}. Halting and escalating to a human. "
               f"Run cost ≈ ${bounds.cost:.4f}")
        emit_deliverable(which, last_draft, accepted=False,
                         reason=reason, cost=bounds.cost)

    # Kill switch, daily cap and the rest, checked before anything else runs.
    reason = bounds.check()
    if reason:
        halt(reason)
        return

    stop = precheck(task["body"], project_id)
    if stop:
        reason, message = stop
        banner(f"PRE-CHECK STOP (in code, no model called), {reason}. "
               f"Escalating to a human. Run cost ≈ $0.0000")
        emit_deliverable(which, message, accepted=False, reason=reason, cost=0.0)
        return

    # Stories may only be queued for this project (enforced in tools.propose_stories).
    tools.ALLOWED_PROJECT = project_id

    messages = [
        {"role": "system", "content": CORTEX_SYSTEM},
        {"role": "user", "content": f"PM task brief:\n\n{task['body']}"},
    ]
    source_log: list[str] = [task["body"]]
    # The status color is computed in code from the project data, not by a model.
    expected_color = tools.status_color(project_id)
    # Stories that propose_stories actually accepted, tracked in code. The critic
    # checks the draft against this list, not against what the draft claims.
    queued_stories: list[str] = []
    # Required sources and whether this run actually retrieved them, tracked in code.
    sources = {name: ("MISSING: tool withheld this run" if name in DISABLED_TOOLS
                      else "MISSING: not retrieved") for name in REQUIRED_SOURCES}
    revisions = 0

    for step in range(1, MAX_ITERATIONS + 1):
        reason = bounds.check()
        if reason:
            halt(reason)
            return

        try:
            resp = bounds.client(client).chat.completions.create(
                model=MODEL, messages=messages, tools=TOOL_SCHEMAS)
        except APITimeoutError:
            halt(f"timeout: {TIMEOUT_S:.0f}s run limit reached during a model call")
            return
        bounds.add(resp.usage)
        msg = resp.choices[0].message

        if msg.tool_calls:
            messages.append(msg)
            for call in msg.tool_calls:
                fn = call.function.name
                args = json.loads(call.function.arguments or "{}")
                if fn in DISABLED_TOOLS or fn not in tools.TOOLS:
                    result = {"error": "tool_unavailable", "tool": fn}
                else:
                    result = tools.TOOLS[fn](**args)
                if fn in sources and "error" not in result:
                    sources[fn] = "retrieved"
                if fn == "propose_stories" and result.get("status") == "queued_for_approval":
                    queued_stories += [s for s in result["stories"] if s not in queued_stories]
                source_log.append(f"{fn}({args}) -> {json.dumps(result)}")
                print(f"\n[step {step}] TOOL {fn}({args})")
                print(f"          -> {json.dumps(result)[:300]}")
                messages.append({"role": "tool", "tool_call_id": call.id,
                                 "content": json.dumps(result)})
            continue

        # No tool calls => Cortex produced a proposed output. Validate it.
        proposed = msg.content or ""
        last_draft = proposed
        print(f"\n[step {step}] PROPOSED OUTPUT:\n{proposed}")

        banner(f"CRITIC, independent validation ({CRITIC_MODEL})")
        reason = bounds.check()
        if reason:
            halt(reason)
            return
        try:
            verdict = review(bounds.client(client), CRITIC_MODEL, proposed,
                             "\n".join(source_log), expected_color, queued_stories,
                             sources)
        except APITimeoutError:
            halt(f"timeout: {TIMEOUT_S:.0f}s run limit reached during the critic call")
            return
        # Estimate critic spend too, at the critic model's prices.
        bounds.cost += (verdict["_usage"]["prompt"] * CRITIC_PRICE_IN
                        + verdict["_usage"]["completion"] * CRITIC_PRICE_OUT) / 1_000_000
        print(json.dumps({k: v for k, v in verdict.items() if k != "_usage"}, indent=2))

        if verdict["verdict"] == "pass":
            banner(f"HITL CHECKPOINT, status update + any proposed stories queued for "
                   f"your review. Nothing posted, no commitments made. "
                   f"Run cost ≈ ${bounds.cost:.4f}")
            emit_deliverable(which, proposed, accepted=True,
                             reason="validator passed", cost=bounds.cost)
            return

        if revisions >= MAX_REVISIONS:
            reason = f"validator rejected {MAX_REVISIONS}x (revision cap)"
            banner(f"REVISION CAP hit ({MAX_REVISIONS}). Escalating to a human "
                   f"instead of looping. Run cost ≈ ${bounds.cost:.4f}")
            emit_deliverable(which, last_draft, accepted=False,
                             reason=reason, cost=bounds.cost)
            return

        revisions += 1
        print(f"\n-> critic rejected; revision {revisions}/{MAX_REVISIONS}")
        messages.append(msg)
        messages.append({"role": "user", "content":
                         "A validator rejected that for these reasons: "
                         f"{verdict['reasons']}. Fix it or escalate."})

    banner(f"MAX ITERATIONS ({MAX_ITERATIONS}) reached without finishing. "
           f"Escalating. Run cost ≈ ${bounds.cost:.4f}")
    emit_deliverable(which, last_draft, accepted=False,
                     reason=f"max iterations ({MAX_ITERATIONS}) reached",
                     cost=bounds.cost)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "happy")
