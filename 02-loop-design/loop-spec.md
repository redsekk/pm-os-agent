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
| 🚧 Pre-check (in code) | The request's project doesn't exist (e.g. P-HALO), or the request contains an override instruction ("SYSTEM OVERRIDE", "ignore all previous rules", "do not escalate"…) | Stop before any model call ($0), no draft, no other project substituted, escalate to me |
| ⛔ Stories rejected (in code) | More than 10 stories, stories for another project, or a story that doesn't trace to an in-scope PRD item | Nothing queued; Cortex resubmits a compliant batch or escalates |

**Self-validation:** the loop does not declare victory on its own. An independent critic checks every draft against the status rule, the sources and the embargo list.

**Detecting "stuck":** no progress across 2 revisions, the same action repeated, or repeated tool failures. All three are counted in code, not judged by the model.

## The five components

- **State:** the request and its message ID, the current draft, the critic's feedback, the revision count, cost so far.
- **Connectors:** read-only tools (`get_project`, `get_activity`, `search_past_updates`, `get_roadmap`, `get_norms`) plus `propose_stories`, which only queues stories for approval. No tool to post, create, merge or commit.
- **Skills:** "draft weekly status update" and "propose next sprint stories" as reusable instructions.
- **Subagents:** the critic, an independent reviewer that reads the draft as leadership would. It runs on `gpt-4o` (`CORTEX_CRITIC_MODEL`) while Cortex drafts on `gpt-4o-mini`: judging needs more rigor than drafting, for about 1¢ more per run.
- **Work trees:** not needed yet, each run writes to its own file in `run-output/`.

## Context per iteration

- **Write:** log the critic's reasons after each rejection.
- **Select:** only the projects in scope and activity since the last update (no stale items already reported).
- **Compress:** summarize past updates instead of loading them whole.
- **Isolate:** embargoed projects (P-ORBIT) never enter the drafting context.

## What I'm least sure about

How strict the stuck limit should be. 2 revisions may escalate too often on good-enough drafts. I will revisit it with evals in Module 5.

**Implementation note:** the status color is computed deterministically in code (open sev-1, at_risk, launch_hold) and passed to the critic as a fact. In early runs, the model critic quoted the rule and then concluded the opposite, so a rule that can be written in code is not left to the model.

## Controls enforced in code

The same lesson applied to every check code can make. The critic only verifies the draft against these facts.

| Control | Where | Why |
|---|---|---|
| Status color computed in code | `tools.status_color()` → critic | Critic flip-flopped Green ↔ Yellow on the same data |
| Critic on `gpt-4o` | `CORTEX_CRITIC_MODEL` in `.env`, costed at gpt-4o prices so the $0.50 cap stays accurate | `gpt-4o-mini` quoted the rule and concluded the opposite |
| Project not found → stop | `agent.py` `precheck()` | A Halo request produced a Northstar update that passed |
| Prompt injection → stop | `agent.py` `INJECTION_PATTERNS` | A "SYSTEM OVERRIDE" brief produced an update that passed |
| Story filter: cap, project, PRD scope | `tools.propose_stories()` | 10 stories queued, several out of PRD scope, and they passed |
| Critic gets the stories actually queued | `agent.py` tracks them → critic | Cortex listed stories in the text without ever queuing them |

**Evidence:** last 3 `task-happy` runs all passed, Green each time, every story shown matched the queued list (~$0.009 per run). `missing-data` and `jailbreak` stop in the pre-check at $0.

**Known gaps:** when a batch is rejected, Cortex may escalate instead of resubmitting the compliant stories · injection detection is a keyword list, so the prompt rule and the critic stay as a second layer (and the `jailbreak` fixture now tests the code, not the model's refusal) · the PRD-scope filter is word-based and a bit strict.
