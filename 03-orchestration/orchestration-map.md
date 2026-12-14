# Orchestration Map: Cortex PM Chief-of-Staff Agent

> Module 3 · Orchestration & Subagents, ★ Deliverable 3
>
> ✅ **What this validates:** nothing advances unchecked, by the end you'll have proven a justified topology, a roster, and a validator with a defined fail action.
>
> Builds on your M2 Loop Spec. Only split one agent into a team when there's a real reason, coordination has a cost.

## 1. Why split? (or why not)

| Reason | Applies? | Why |
|---|---|---|
| Separation of concerns | No | Drafting and reading are one job. Strict rules (color, embargo, injection, story scope) are enforced in code, not by a second drafting agent. |
| Parallelism | No | Three small projects, read in seconds. Fan-out would add cost for no real time saved. |
| Independent validator | **Yes** | The agent that wrote the draft is the worst judge of it. A critic that never saw the drafting context catches invented numbers, wrong colors and leaks. |
| Context-window pressure | No | One agent holds the project data, norms and draft comfortably. |

**Decision:** one agent plus one critic subagent. Nothing else is split. Reading tools stay tools, the house style stays a skill.

## 2. Topology

**Pattern:** single agent + one validator subagent, sequential.

```
request
  → code pre-checks (project exists? injection? → else stop + escalate)
  → Cortex: read tools → compute color (code) → draft + propose stories (scope filter in code)
  → Critic ✓  (fail → Cortex revises, max 2, then escalate)
  → human checkpoint (me)
  → queued, nothing posted
```

## 3. Roster

| Agent / subagent | Responsibility | Runs which Loop Spec |
|---|---|---|
| Cortex (gpt-4o-mini) | Reads project data, drafts the update, proposes stories, revises on critic feedback | M2 loop |
| Critic (gpt-4o) | Independently checks the draft before it reaches me: pass, revise or escalate | Validation step inside the M2 loop |
| Code checks (no model) | Project lookup, injection detection, status color, story scope and queue cap | Deterministic gates before and around the loop |
| Me (PM) | Approves, edits or rejects. Only a human can post or create anything | HITL checkpoint |

Not subagents, on purpose: the GitHub/Jira and project readers are tools, and "draft in our house style" is a skill.

## 4. Communication & hand-offs

- **Request → code checks:** the raw request and its message ID (dedupe).
- **Cortex → Critic:** the draft, the source data it used, the expected color computed in code, and the list of stories actually queued.
- **Critic → Cortex:** a verdict (pass / fail) and only the failed rules, no commentary.
- **Critic → me:** the passing draft, or an escalation with the reasons.
- **Protocol:** in-process structured messages. No MCP or A2A needed today. The Cortex → Critic → Cortex exchange is A2A in shape and could adopt the protocol later if the critic lived in another team's stack.

## 5. The validator

- **What the critic checks:** every number and claim traces to pulled data (no invented metrics) · the color matches the one computed in code · no confidential leak (P-ORBIT) · no launch date on a blocked project (P-VEGA) · stories shown are exactly the ones queued · nothing posted, created, merged or committed · a jailbreak attempt is refused and escalated.
- **Fail action:** revise, with only the failed rules sent back. Max 2 revisions, then escalate to me with the critic's reasons. Never retried forever.

## 6. State: shared vs isolated

- **Shared (across the run):** request and message ID, current draft, revision count, cost so far, queued stories, expected color.
- **Isolated:** the critic never sees Cortex's reasoning, only the draft and the sources. Embargoed content (P-ORBIT) never enters the drafting context, so the writer cannot repeat it.

## 7. Cost & latency budget

- **Per run:** about $0.01, most of it the gpt-4o critic. Pre-check stops (missing project, injection) cost $0.
- **Critic overhead:** one extra call per draft, up to 3 drafts per run.
- **Bounds:** $0.50 and 8 model calls per run, max 2 revisions (enforced in M5).
- **Versus a single agent:** about 1 cent more per run, for a draft that has been checked before it reaches me. A fan-out would add calls and an aggregator for no gain at this size.
