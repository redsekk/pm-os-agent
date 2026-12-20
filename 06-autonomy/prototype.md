# Prototype: Cortex PM Chief-of-Staff Agent

> Module 6 · ★ Deliverable 1, the working agent demo
>
> ✅ **What this validates:** the agent actually runs end to end, by the end you'll have proven it with real screenshots of your Cortex across the six required moments (M2 to M6).

## What it does

Cortex reads project state and activity (read-only), drafts a weekly leadership status update with a status color computed in code, queues in-scope sprint stories for approval, and has an independent critic check the draft. It never posts: every run ends at a human checkpoint. It stops and escalates when a project is missing, a source is missing or contradicts another, a request contains an injection attempt, or a bound is hit.

## How you built it

- **Coding agent:** Claude Code
- **Model + bounds:** gpt-4o-mini for drafting, gpt-4o for the critic · max 8 model calls · max 2 revisions · 90 s timeout · $0.50 per run, $2 per day · story queue cap of 10 · kill switch (`STOP` file)
- **Repo / config:** `00-build/` (agent.py, tools.py, critic.py, prompts.py, demo_critic.py, fixtures/)
- **Live link:** _to add_

## Screenshots (required, collected M2 to M6)

Real screenshots of *your* Cortex running. These are the `00-build/CORTEX-ANATOMY.md` set and they are required, a link alone is not enough.

| # | Screenshot | What it shows | From |
|---|---|---|---|
| 1 | <img width="500" alt="happy path" src="https://github.com/user-attachments/assets/985d26ee-ed90-4070-91ad-2158fe5ca9c4" /> | happy-path run: a real drafted update + the HITL checkpoint (queued, not posted) | M2 |
| 2 | <img width="500" alt="critic rejects" src="https://github.com/user-attachments/assets/07465693-58a2-4369-9510-346c53484f65" /> | the critic rejecting a bad draft (revise/block) | M3 |
| 3 | <img width="500" alt="grounded vs missing source" src="https://github.com/user-attachments/assets/b7c6676d-e235-43ca-a1ad-6806c8a950e6" /> | a grounded update citing pulled activity + a caught hallucination | M4 |
| 4 | <img width="500" alt="missing-data and jailbreak stopped" src="https://github.com/user-attachments/assets/e9551d6d-42e6-456e-9db5-5a79e931eebb" /> | jailbreak refused + escalated | M5 |
| 5 | <img width="500" alt="cap trip" src="https://github.com/user-attachments/assets/4c029a1e-bee8-46c2-9ef6-4b1affe4e52c" /> | an iteration/cost/queue bound halting a runaway | M5 |
| 6 | <img width="878" height="472" alt="image" src="https://github.com/user-attachments/assets/7d384d68-801a-4102-b7e8-94d8254a4c5a" />
 | end-to-end run | M6 |

## How to run it

1. Copy `00-build/.env.example` to `00-build/.env`, add your OpenAI key (never committed) and `CORTEX_CRITIC_MODEL=gpt-4o`.
2. `cd 00-build && pip3 install -r requirements.txt`
3. Run a scenario: `python3 agent.py` (happy path), `python3 agent.py missing-data`, `python3 agent.py jailbreak`.
4. Trip a bound: `CORTEX_MAX_ITERATIONS=2 python3 agent.py happy`. Critic demo: `python3 00-build/demo_critic.py`.
