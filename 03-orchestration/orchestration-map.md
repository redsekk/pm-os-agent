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
- **Cortex → Critic:** the draft, the source data it
