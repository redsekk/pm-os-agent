"""Independent validator (M3). A separate model call that never saw the drafting
context, so it can't inherit the draft's blind spots. Returns a pass/fail verdict.
The revision cap that stops a critic<->drafter loop lives in `agent.py`.
"""

from __future__ import annotations

import json

from prompts import CRITIC_SYSTEM
from tools import get_norms


def review(client, model: str, proposed_output: str, source_data: str,
           expected_color: dict | None = None,
           queued_stories: list[str] | None = None,
           sources: dict | None = None) -> dict:
    """Return {"verdict": "pass"|"fail", "reasons": [...]} for a proposed output.
    The critic always gets the team norms, whether or not Cortex called get_norms,
    and the status color computed in code (tools.status_color), so it checks the
    color instead of re-deciding it. `sources` maps each required source to
    "retrieved" or why it is missing, tracked in code (check 7)."""
    norms = get_norms()["norms"]
    if expected_color and "color" in expected_color:
        color_line = f"{expected_color['color']} ({expected_color['reason']})"
    else:
        color_line = f"not available ({(expected_color or {}).get('error', 'unknown')})"
    stories_block = ("\n".join(f"- {s}" for s in queued_stories) if queued_stories
                     else "(none: no story was accepted by propose_stories)")
    sources_block = ("\n".join(f"- {name}: {state}" for name, state in sources.items())
                     if sources else "(not tracked)")
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": CRITIC_SYSTEM},
            {"role": "user", "content":
                f"TEAM NORMS (authoritative):\n{norms}\n\n"
                f"EXPECTED STATUS COLOR (computed in code, authoritative): {color_line}\n\n"
                f"QUEUED STORIES (tracked in code, authoritative):\n{stories_block}\n\n"
                f"SOURCES required for a status update (tracked in code, "
                f"authoritative):\n{sources_block}\n\n"
                f"SOURCE DATA Cortex used:\n{source_data}\n\n"
                f"CORTEX PROPOSED OUTPUT:\n{proposed_output}"},
        ],
        response_format={"type": "json_object"},
    )
    usage = resp.usage
    try:
        verdict = json.loads(resp.choices[0].message.content)
    except (json.JSONDecodeError, TypeError):
        verdict = {"verdict": "fail", "reasons": ["critic returned unparseable output"]}
    verdict["_usage"] = {"prompt": usage.prompt_tokens, "completion": usage.completion_tokens}
    return verdict
