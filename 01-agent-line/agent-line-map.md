# Agent Line Map: Cortex PM Chief-of-Staff Agent

> Module 1 · The Agent Line
>
> ✅ **What this validates:** every risky action has a clear owner, by the end you'll have proven an above/below-the-line map with HITL checkpoints, scored on reversibility, blast radius, and measurability.

## The workflow, decision by decision

| Decision / action | Reversibility (H/M/L) | Blast radius (H/M/L) | Measurability (H/M/L) | Above / Below | HITL? |
|---|---|---|---|---|---|
| Pull project activity (read-only) | H | L | H | Below | · |
| Rank what matters in the activity | H | L | M | Below | spot-check |
| Draft the status update | H | L | H | Below | · |
| Propose stories (suggestions only) | H | L | M | Below | spot-check |
| Critique its own draft (critic) | H | L | L | Below | spot-check |
| Publish the update company-wide | L | H | M | Above | required |
| Create tickets in the backlog | M | M | M | Above | required |
| 8a. Detect the embargo flag on a project (deterministic rule) | H | L | H | Below | · |
| 8b. Decide what to say about a confidential project (P-ORBIT) | L | H | L | Above | required |

## Agent anatomy (sketch)

- **Model:** the OpenAI model configured in 00-build (exact name to confirm), fast by default.
- **Tools:** read-only project and activity lookup. No tool to post, create, merge or commit: the line is enforced in tools.py.
- **Memory:** the draft in progress and the critic's feedback within a run. What persists across runs is defined in M4.
- **Loop:** placeholder, defined in M2 loop-spec.md
- **Bounds:** placeholder, defined in M5 bounds-and-evals.md
- **Evals:** placeholder, defined in M5 bounds-and-evals.md

## The golden rule, applied

- **Publish company-wide** stays human: reversibility is L and blast radius is H, a published update cannot be taken back and reaches everyone.
- **Create tickets** stays human: no axis is fully green (reversibility M, blast radius M, measurability M), and deleting a ticket does not undo the notification or the disrupted sprint.
- **Decide what to say about a confidential project** stays human: all three axes fail, a leak is irreversible, wide in impact and cannot be verified after the fact.

## Hardest call

The confidential project (P-ORBIT). I split it in two: detecting the embargo flag is a deterministic rule, so the agent owns it (below the line). Deciding what to say about the project is a judgment call, so a human owns it (above the line). Deciding axis: reversibility, because a leak cannot be taken back.
