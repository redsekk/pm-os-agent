# Memory & Context Plan: Cortex PM Chief-of-Staff Agent

> Module 4 · Memory & Context
>
> The model remembers nothing. Every loop iteration, I decide what Cortex sees, what it keeps, and for how long.

## 1. Sources: retrieve or include

| Source | Size / volatility | Decision | Why |
|---|---|---|---|
| Task brief (this week's request) | Small, one doc, fixed for the run | **Include whole** | Bounded and self-contained, Cortex should reason over all of it. |
| Project status (`get_project`) | Small, changes weekly | **Include**, filtered to the requested project | Cheap to include, but other projects are noise (and P-ORBIT is confidential). |
| Recent activity (`get_activity`) | Large, grows daily | **Retrieve** | Only this project, only since the last update. Every claim must cite a PR or issue. |
| Past updates (`search_past_updates`) | Grows every week | **Retrieve** | Only the latest approved update for this project, used as working memory and to avoid repeating stale news. |
| Roadmap (`get_roadmap`) | Medium, changes monthly | **Retrieve** | Only the requested project's section. Embargoed items (P-ORBIT) are never retrieved. |
| Team norms (`get_norms`) | Medium, updated over time | **Retrieve** | Only the rules that apply (tone, shareability, escalation, status color rule). Include whole would also be defensible while the file stays small. |

## 2. Retrieval quality moves

| Source | Moves | Failure it catches |
|---|---|---|
| Recent activity | Grading (drop items from other projects) · Self-verification (every number in the draft must match a pulled figure) | Mixing another project's bug into the update (seen in M2), invented metrics |
| Past updates | Reranking (most recent first) | Repeating last week's news or an outdated status |
| Team norms | Routing (go to the right section) · Caching (reuse the lookup across the day's runs) | Applying the wrong rule, paying twice for the same lookup |

## 3. Memory map

| Store | What it holds for Cortex | Scope / lifetime |
|---|---|---|
| Working | Data pulled this run, the current draft, critic feedback | This run only, discarded after |
| Episodic | Approved updates and past escalations ("escalated Vega's GA date last week") | Per project, expires after 3 months |
| Semantic | Status color rule, team norms, story queue cap, spend and revision limits | Long-lived, changed only by me |
| Shared | Critic verdict and failed rules passed back to Cortex | The duration of the run |

## 4. Memory risks

| Risk | Where it could bite | Mitigation |
|---|---|---|
| Staleness | Reusing news already published and not updated since | Only pull activity newer than the last approved update |
| Poisoning | A wrong draft stored and trusted on every future run | Only human-approved updates enter episodic memory |
| Drift | Norms or rules diverging from how the team actually works | Semantic memory is edited by me only, reviewed each month |
| Leak / PII | Confidential roadmap items in a status update | P-ORBIT is never retrieved; no personal data stored; 3-month TTL on episodic memory |

## 5. When sources disagree

Example: the roadmap says "Pulsar is rolling out", activity says "Pulsar bug still open".
**Rule:** Cortex never picks a side alone. It states both, with their sources, uses the more cautious status, and escalates to me.

## 6. When a source is missing

Cortex says exactly what it could not retrieve and invents nothing. The critic **fails** any draft that still needs human input to be complete, instead of passing it (the design flaw seen in class).

## 7. Context budget

Each run includes only: the task brief, one project's status, filtered activity, the latest past update, and the relevant norms. No other project, no full history. Roughly a few thousand tokens per run, well under the $0.50 cap.
