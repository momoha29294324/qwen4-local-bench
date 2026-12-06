# Pi setup used with Qwen4

- `AGENTS.md`: the global rules file (`~/.pi/agent/AGENTS.md`), loaded in every session. Each line answers a failure actually seen in a session; budget 4,000 characters.
- `extensions/mtp-stats.ts`: shows llama.cpp MTP draft acceptance in Pi's status bar (`MTP 86 % (last 81 %) · ×1.86`), read from the server log. Drop it in `~/.pi/agent/extensions/` and adjust `LOGDIR`.

## Effect of the rules file (same 4.8K-char game prompt, Three.js FPS)

| | Before (2026-12-05) | After (2026-12-06) |
|---|---|---|
| First build | 31 min, 49 turns, 67.4K output tokens | **23.5 min, 37 turns, 42.5K tokens** |
| Follow-up (guidance + jump) | 13 turns, 18.8K tokens | **11 turns, 9.9K tokens** |
| Tool errors | 4 (giant multi-file script crash, browser) | 1 |
| MTP acceptance | — | 86 % |

One run each, so treat it as a signal, not a measurement. The browser failure was partly infrastructure (an IPv4/IPv6 tunnel mismatch, since fixed).
