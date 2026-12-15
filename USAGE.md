# Usage

One row per agent session. In Gemini CLI, type `/stats` before you quit and copy the input and output tokens. Copilot shows credits instead of tokens: write those in the credits column. The free tier charges nothing, so record what the session **would cost at the provider's published list price**, and note once below the table which price list you used. Leave the cost empty for rows that only show credits.

| Date | Tool | Input tokens | Output tokens | Credits (if no tokens) | List-price cost |
|---|---|---|---|---|---|
| 2026-12-08 | Claude (claude.ai project, wrote server.py) | n/a | n/a | not shown (Claude Pro) | |
| 2026-12-14 | Claude Code CLI, run A (claude-opus-5-5) | 113 669 (6 + 11 730 cache write + 101 933 cache read) | 193 | | $0.12 |
| 2026-12-14 | Claude Code CLI, run B (claude-opus-5-5) | 117 032 (8 + 9 852 cache write + 107 172 cache read) | 311 | | $0.11 |

Prices: Anthropic list price for claude-opus-5-5, as computed by Claude Code (`total_cost_usd`).
| 2026-12-14 | Claude Code (desktop, Remote Control), whole-app build | not shown | not shown | | |
