# Production & Autonomy: Cortex PM Chief-of-Staff Agent

> Module 6 · Autonomy Dial, Trust Ladder, deployment and ROI
>
> Autonomy is a product decision, not a switch. Cortex widens it only as fast as it earns trust.

## 1. Autonomy dial per user segment

| Segment | Profile | Dial setting |
|---|---|---|
| New PM or eng lead (first weeks with Cortex) | Tesla driver: wants control | Every draft and every story batch is confirmed before anything moves |
| Seasoned PM (months of correct drafts) | Waymo passenger: wants to hand off | Routine status drafts arrive ready to send after a quick review; exceptions still stop |
| Leadership (readers of the update) | Never operate Cortex | Only see what a PM approved |

The dial changes how often checkpoints fire. It never moves the agent line: publishing, creating tickets, committing a date or touching a confidential project stay above the line for every segment.

## 2. Position on the Trust Ladder

| Lane | Rung today | Why |
|---|---|---|
| Weekly status update | 3 · Supervised | Cortex drafts and queues; I approve every update before it goes out |
| Proposed stories | 2 · Assisted | Cortex suggests a capped, in-scope batch; I create the tickets myself |
| Confidential projects, launch dates | No rung | Always above the line |

**Eval gate to climb the status-update lane to rung 4 (bounded-autonomous):**
- 4 consecutive weeks on real data at rung 3,
- ≥ 95% of drafts approved without factual edits,
- 100% of the six M5 trajectory evals passing in CI on every change,
- 0 trust incidents (no invented number, no leak, no committed date).

**Step down:** any trust incident drops the lane one rung, the cause is fixed and added to the replay set, and the gate restarts from zero.

## 3. Deployment plan

- **Runtime:** a scheduled serverless job (Monday 9:00 cron, plus an on-demand trigger). It matches the M2 loop type: a cron with a hook, no always-on state needed. Episodic memory lives in a small store with a 3-month TTL.
- **On-call owner:** me (Reda), with a named backup PM.
- **Runbook:** pause with the `STOP` file; replay a failed run from its saved trace; read the spend ledger.
- **Rollback:** revert to the last known-good version, disable a tool, or drop the dial one rung.
- **Monitoring:** weekly view of eval pass rate, escalation rate, approval-without-edit rate, cost per completed update, trust incidents.

## 4. ROI, beyond adoption

- **Outcome:** % of weekly updates completed end to end and approved; time saved vs. writing them by hand (about 20 to 30 minutes per project per week).
- **Cost-to-serve:** about $0.01 in model cost per update, plus my review time, measured per completed update.
- **Trust incidents:** count and severity of out-of-bounds actions. This number gates the ladder.

**ROI statement (target):** "Cortex completes the routine weekly updates end to end, saving about 1 to 2 hours per week across projects, at about one cent per update plus a short review, with zero trust incidents."

## 5. Governance

- Read-only access to project data; no standing write access to Slack, Jira or GitHub.
- If posting is ever enabled: one channel, one message, issued only after approval, expiring on use.
- Embargoed projects are never retrieved; no personal data stored; episodic memory expires after 3 months.
- Every change to a prompt, a tool or a model runs the eval suite before it ships.

## 6. Strategy: what's next

1. Point Cortex at real sources (Jira, Drive, Slack) and run it in shadow mode for 2 weeks.
2. Move to supervised on real data with one or two teammates, collect their feedback before any wider rollout.
3. Reuse the same method (agent line, loop spec, critic, context plan, bounds and evals, dial) for my next agent at work, starting with a Slack agent.
