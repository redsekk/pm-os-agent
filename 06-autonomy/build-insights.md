# Build Insights: Cortex PM Chief-of-Staff Agent

> Module 6 · What building Cortex taught me

## 1. A written rule beats a smart model
Without a written status rule, the critic flip-flopped between Green and Yellow on the same open ticket. Even with the rule written in the prompt, gpt-4o-mini quoted it and concluded the opposite. Computing the color in code fixed it for good. **Anything that can be a rule in code should not be left to the model.**

## 2. Small model to draft, strong model to judge
Drafting stayed on gpt-4o-mini; the critic moved to gpt-4o. Judging needs more rigor than writing, and it cost about one cent more per run.

## 3. Fixing one case can break another
Loosening an over-strict critic made it too lenient: missing-data and jailbreak started passing. Comparing with the original code proved it was a regression. **Every change runs against all scenarios, not just the happy path.**

## 4. The critic must list every failure
Faced with an invented number and an invented date, the critic flagged only the date. A human fixing that one reason would have shipped the fake number. The critic now lists every failing check.

## 5. Code checks before model checks
Missing project, injection attempt and out-of-scope stories are now caught in code, before any model call, at $0. The critic is kept for judgment calls only.

## 6. Missing or conflicting context must stop the run
With a source withheld, Cortex didn't invent, but the critic first passed a draft that still needed human input. Incomplete drafts now fail, and conflicting sources are cited and escalated, never resolved alone.

## 7. Bounds live outside the model
Timeout, daily spend cap and kill switch were added in code. The jailbreak and the iteration cap both stopped on code, not on the model's goodwill.

## 8. What I'd do differently
Start from the evals: write the six trajectory cases on day one and run them on every change. Most of my debugging time came from fixing one scenario while unknowingly breaking another.
