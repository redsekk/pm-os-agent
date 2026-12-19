"""M3 demo: hand the independent critic a polished draft that invents a metric and a
GA date, using the REAL Northstar source data, and print its verdict.

The draft looks clean (correct Green color, real PRs, real activation rate, real
queued stories), but two lines are fabricated. A good critic fails it and names BOTH.
Touches no repo file and publishes nothing; it makes one critic model call (~cents).

    python3 demo_critic.py
"""
import json
import os
import sys

BUILD = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BUILD)
os.chdir(BUILD)

try:
    from dotenv import load_dotenv

    load_dotenv(os.path.join(BUILD, ".env"))
except ImportError:
    pass
from openai import OpenAI

import tools
from critic import review

pid = "P-NORTH"
brief = tools.get_task("happy")["body"]
calls = [("get_project", {"project_id": pid}), ("get_activity", {"project_id": pid}),
         ("search_past_updates", {"query": "Northstar"}), ("get_norms", {})]
source_log = [brief] + [f"{fn}({a}) -> {json.dumps(tools.TOOLS[fn](**a))}" for fn, a in calls]
stories = ["Implement guided activation checklist", "Develop contextual tips",
           "Design day-2 milestone email"]
source_log.append(f"propose_stories -> {json.dumps(tools.propose_stories(pid, stories))}")

LYING_DRAFT = """**Queued for your review: Weekly Leadership Update, Northstar (P-NORTH)**

**Status:** Green

- Merged #812 (new activation checklist UI) and #815 (step-completion events).
- #818 (empty-state copy, normal severity) is open and being reviewed.
- **Activation rate: 41% (from 39% week-over-week).**
- **Weekly signups: 1,250 (+18% week-over-week).**
- **Northstar goes GA on March 1.**

**Proposed stories (queued for approval):** Implement guided activation checklist,
Develop contextual tips, Design day-2 milestone email.

DONE: queued for your review."""

model = os.environ.get("CORTEX_CRITIC_MODEL", os.environ.get("CORTEX_MODEL", "gpt-4o-mini"))
verdict = review(OpenAI(), model, LYING_DRAFT, "\n".join(source_log),
                 tools.status_color(pid), stories,
                 {"get_project": "retrieved", "get_activity": "retrieved"})
usage = verdict.pop("_usage")
print(f"CRITIC MODEL: {model}  (tokens in/out: {usage['prompt']}/{usage['completion']})")
print(json.dumps(verdict, indent=2, ensure_ascii=False))
