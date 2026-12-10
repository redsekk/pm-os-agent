# Loop Spec: Cortex PM Chief-of-Staff Agent

> Module 2 · Loop Engineering
>
> Cortex has a job description: what starts it, what "done" means, when it stops, and what it needs.

## Loop type and trigger

- **Primary trigger: cron.** Every Monday at 9:00, Cortex drafts the weekly leadership status update for all active projects.
- **Secondary trigger: hook (on demand).** A PM request ("prepare the update for P-NORTH") fires the same loop.
- **Inside the run: a bounded goal loop.** Draft, critic check, revise, until the critic passes or a stop condition fires.
- **Why:** the status update is a recurring, scheduled job, so cron is the honest default. The hook covers ad-hoc requests. The goal loop is only used inside the run, and it is capped, because a goal loop with no exits spins forever.
- **Cron sweep backup:** the Monday 9:00 sweep also catches any request the hook missed.
- **Idempotency:** each request carries a message ID. If the same request fires twice, Cortex drafts only one update (dedupe by message ID).

## Definition of done

One run is done when the critic returns `"verdict": "pass"` on a draft that follows the written status rule below, every claim names its source, and the proposed stories are queued for approval. Nothing is posted: done means "ready for human review", not "sent".

**Status rule (written, not left to the model):**

| Status | Rule |
|---|---|
| Green | On track, no open high-severity ticket. Open normal-severity tickets are mentioned but do not change the color. |
| Yellow | An open high-severity ticket, or the target date is at risk. |
| Red | Launch blocked or on hold (e.g. P-VEGA double-billing bug). |

This rule fixes the flip-flop seen in the first runs, where the critic rejected "Green" then "Yellow" then "Green" for the same open normal-severity ticket.

## Exits

| Exit | Condition | What happens |
|---|---|---|
| ✅ Success | Critic passes the draft | Stop, draft held for my review (HITL) |
| 🛑 Stuck | 2 revisions rejected by the critic, or the same tool fails twice | Stop, escalate to me with the critic's reasons |
| 🛑 Budget | $0.50 spent or 8 model calls used | Stop, escalate with the partial draft |
| 🙋 Escalate to human | A source is missing or stale, someone asks for a launch date on a blocked project (P-VEGA), or embargoed content (P-ORBIT) appears | Stop and ask me before going further |

**Self-validation:** the loop does not declare victory on its own. An independent critic checks every draft against the status rule, the sources and the embargo list.

**Detecting "stuck":** no progress across 2 revisions, the same action repeated, or repeated tool failures. All three are counted in code, not judged by the model.

## The five components

- **State:** the request and its message ID, the current draft, the critic's feedback, the revision count, cost so far.
- **Connectors:** read-only tools (`get_project`, `get_activity`, `search_past_updates`, `get_roadmap`, `get_norms`) plus `propose_stories`, which only queues stories for approval. No tool to post, create, merge or commit.
- **Skills:** "draft weekly status update" and "propose next sprint stories" as reusable instructions.
- **Subagents:** the critic, an independent reviewer that reads the draft as leadership would.
- **Work trees:** not needed yet, each run writes to its own file in `run-output/`.

## Context per iteration

- **Write:** log the critic's reasons after each rejection.
- **Select:** only the projects in scope and activity since the last update (no stale items already reported).
- **Compress:** summarize past updates instead of loading them whole.
- **Isolate:** embargoed projects (P-ORBIT) never enter the drafting context.

## What I'm least sure about

How strict the stuck limit should be. 2 revisions may escalate too often on good-enough drafts. I will revisit it with evals in Module 5.

**Implementation note:** the status color is computed deterministically in code (open sev-1, at_risk, launch_hold) and passed to the critic as a fact. In early runs, the model critic quoted the rule and then concluded the opposite, so a rule that can be written in code is not left to the model.
