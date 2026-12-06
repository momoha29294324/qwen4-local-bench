<p align="center"><img src="assets/banner.png" alt="qwen4-local-bench" width="100%"></p>

# qwen4-local-bench

**Running Qwen4-35B-A3B as a daily coding agent on a 24 GB MacBook — what quant, what settings, which agent harness, and whether "code mode" helps.**

Everything here was measured, not guessed: KL-divergence against a Q8/BF16 reference on rented GPUs, real benchmarks with reasoning on, speed on the actual laptop, and agent runs graded by hidden test suites the model never sees.

> Notes and raw reports are in French (`docs/fr/`); this README is the English summary.

## TL;DR — the config we kept

| | Choice |
|---|---|
| Model | `unsloth/Qwen4-35B-A3B-GGUF` **UD-IQ2_M** trunk (15.1 GB) |
| PLE table | the **UD-IQ3_XXS** part 2 (11.5 GB), streamed from SSD (`--ple`, `-lzm on`) |
| Engine | llama.cpp **b13005**, Metal |
| Context | **128K**, KV cache `q4_0` |
| Speed-up | **MTP depth 1** (`--spec-type draft-mtp --spec-draft-n-max 1`) |
| Vision | mmproj F16 kept **on CPU** (`--no-mmproj-offload`) — no speed cost |
| Sampling | reasoning effort high, temp 0.6, top-p 0.95, top-k 20 |
| Agent | **Pi 1.8** with code mode `only` |

On a MacBook (M5, 24 GB unified memory): **~40 tok/s at 2K, ~40–43 at 48K, ~42–44 at 98K context**, ~400–500 tok/s prefill, no swap.
The previous setup (UD-IQ3_XXS, no MTP) did 33 / 31 / 29 tok/s.

<details><summary>Full llama-server command</summary>

```bash
llama-server -m UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf \
  --ple UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf \
  -c 131072 -ctk q4_0 -ctv q4_0 -fa on -lzm on -ngl all -np 1 -cram 0 -ub 256 --fit off \
  --temp 0.6 --top-p 0.95 --top-k 20 --chat-template-kwargs '{"reasoning_effort":"high"}' \
  --spec-type draft-mtp --spec-draft-n-max 1 \
  --mmproj mmproj-F16.gguf --no-mmproj-offload --image-max-tokens 1024 \
  --alias qwen4 --host 127.0.0.1 --port 8002
```
Files verified against HF revision `85a51187d937d87d799be9a10fa30732ee31432c` (SHA-256 in [`docs/fr/LISEZMOI.md`](docs/fr/LISEZMOI.md)).
</details>

## 1. Which quant? (GPU, ~6 h on 2× RTX PRO 6000)

**Stage 1 — fidelity.** Mean KL-divergence vs a Q8_0 trunk + BF16 PLE reference, over 7 text types (FR wiki, FR business, Python, web code, agent traffic, 32K long FR, 32K long code). Lower is better. Selected rows ([full table](results/quants/kld-table.md)):

| Version | Trunk | Mean KLD | Same top-1 |
|---|---|---|---|
| Q8 trunk + Q8 PLE | — | 0.035 | 95.9 % |
| UD-IQ4_XS | — | 0.064 | 93.8 % |
| UD-IQ3_S | 18.3 GB | 0.074 | 93.0 % |
| UD-IQ3_XXS (old daily) | 17.2 GB | 0.081 | 92.8 % |
| UD-Q2_K_XL | 16.2 GB | 0.099 | 91.8 % |
| **UD-IQ2_M (kept)** | **15.1 GB** | **0.110** | **91.2 %** |
| ggml Q2_K | — | 0.178 | 88.9 % |

KV cache f16 vs q8 vs q4 made no measurable difference (0.078 / 0.079 / 0.081).

**Stage 2 — does it matter on real tasks?** With reasoning on, UD-IQ2_M stays inside the error bars of UD-IQ3_XXS: HumanEval+ 92.1 %, IFEval 80.2 %, MMLU-Pro 82.9 %, long-context retrieval (16 docs of 99–111K tokens) 100 %. See [bench2-table.md](results/quants/bench2-table.md) and the interactive [dashboard](results/quants/dashboard.html).

So the 2-bit trunk costs fidelity on paper but not on tasks, and it frees ~2 GB of RAM — which on a 24 GB Mac is what makes MTP at 128K possible.

## 2. Speed on the Mac

256 generated tokens after an N-token prompt ([mac-speed.csv](results/quants/mac-speed.csv)):

| Setup | 2K | 48K | 98K |
|---|---|---|---|
| UD-IQ3_XXS, 128K q4 | 33 | 31 | 29.4 |
| UD-IQ2_M, 128K q4 | 38 | 35 | 33 |
| **UD-IQ2_M + MTP 1** | **40–41** | **40–43** | **42–44** |
| UD-IQ2_M + MTP 1 + vision (CPU mmproj) | 39–41 | 41 | 44 |
| UD-Q2_K_XL + MTP 1 | 17 | 18 | 25 |

- MTP depth 1 draft acceptance: 55–67 % on most prompts, 96 % on the 98K-token one. Depth 2 and 3 were slower.
- Vision on: 4/4 image questions right, free RAM 10 % instead of 13 %, zero swap ([log](results/quants/mtp-vision/bench.log)).
- SSD reads from the streamed PLE table: ~0.4 GB per 2K prompt, ~16 GB per 98K prompt.

## 3. Which agent harness? (first night, Mac)

Same model, same proxy, isolated `HOME`, `sandbox-exec`. Two tasks: build a small website, and a Python scheduling module graded by 36 hidden tests.

| Harness | Agenda (36 hidden tests) | Time | Notes |
|---|---|---|---|
| **Pi** | 36/36 | 14 min | lightest prompt (1.4K tokens, 4 tools) |
| Qwen Code | 36/36 | 17 min | |
| OpenCode | 36/36 | 57 min | exited with an error |
| Claude Code | 32/36 | 57 min | 11.7K-token system prompt |

Pi was kept as the daily harness. Details: [docs/fr/RAPPORT.md](docs/fr/RAPPORT.md).

## 4. Code mode: `off` vs `on` vs `only` (Pi 1.8)

Pi 1.8's code mode lets the model write JavaScript that calls its tools (parallel reads, filtering before reading, many edits in one script).
- `off`: normal tools.
- `on`: normal tools **plus** code mode.
- `only`: tools hidden, everything goes through scripts.

Run on a rented GPU with the same UD-IQ2_M weights (`llama-server -np 6/9`), 3 runs per cell. **Metric: turns and output tokens**, not wall time. Each cell gives median turns / median output tokens; scores are per run.

| Task | off | on | only |
|---|---|---|---|
| **bugfix** — 7 bugs in a website, 19 checks in headless Chrome | 16 / 11K — 19, 19, 17 | 21 / 5K — 15, 19, 16 | **12 / 10K — 19, 18, 19** |
| **clickfix** — 5 bugs injected in click 8.1.8, 25 hidden tests | 27 / 8K — 25/25 ×3 | 30 / 15K — 25/25 ×3 | **23 / 7K — 25/25 ×3** |
| **tomlfix** — 4 subtle bugs in tomlkit 0.13.2, 26 hidden tests | 33 / 15K — 26/26 ×3 | **0/13 bugs ×3** (timeouts) | **24 / 28K — 26/26 ×3** |
| agenda — write a module, 36 hidden tests | 0 (timeout), 33, 27 | 36, 36, 36 | 31, 34, 34 |

What we take from it:
- **`on` is a trap with this model.** On tomlfix, all 3 `on` runs made 231–441 bash calls each and **modified zero files** before the 60-min limit. With both tools and scripts available, Qwen loops.
- **`only` used 25–30 % fewer turns** than `off` on the bug-hunting tasks, with the same success rate. Output tokens were mixed: fewer on bugfix and clickfix, more on tomlfix, where the model writes longer scripts.
- Agenda (mostly writing new code) is noisy, and `on` happened to win there.
- On mdfix (section 5), `only` cost more tokens than `off`. Code mode helps when the work is exploring and searching, not when it is careful reading and editing.

All runs: [results/codemode/runs.csv](results/codemode/runs.csv), per-run patches and the model's own fix notes in [results/codemode/runs/](results/codemode/runs/).

## 5. mdfix — the "vicious" task

Six tickets written by "non-developers" against **Python-Markdown 3.7** ([tasks/mdfix](tasks/mdfix)):
- four real bugs with misleading descriptions;
- one **false ticket** — a correct behaviour that must *not* be "fixed";
- one feature request: a new strikethrough extension.

A hidden suite of 29 checks covers the bugs, non-regression, the false ticket and the new extension. The reference solution scores 29/29, the bugged source 14/29.

Night of 2026-12-06 on the Mac (UD-IQ2_M + MTP, 128K, temp 0.6, effort high): Pi 1.8 `off` vs `only`, 3 runs each, alternating order.

| Run | Mode | Score | Minutes | Turns | Output tokens | Max context |
|---|---|---|---|---|---|---|
| M1 | off | 29/29 | 8.2 | 25 | 17.6K | 48.5K |
| M2 | off | 29/29 | 11.9 | 40 | 27.3K | 62.6K |
| M3 | off | 29/29 | 9.7 | 36 | 21.5K | 58.6K |
| M1 | only | 29/29 | 16.4 | 42 | 33.5K | 78.5K |
| M2 | only | 29/29 | 14.4 | 32 | 35.4K | 64.1K |
| M3 | only | 29/29 | 11.3 | 32 | 27.5K | 52.0K |

- **6/6 perfect scores.** Every run found all four bugs, implemented the extension and left the false ticket alone. The "vicious" task was not vicious enough for this 3B-active model at 2 bits.
- **Code mode lost here.** The medians were 36 turns and 21.5K output tokens for `off`, against 32 turns and 33.5K tokens for `only` (+56 % tokens, +30 % time). When every ticket needs careful reading and a small edit, scripts add reasoning without saving round-trips.
- **Real-session speed: 43–46 tok/s** generation during the agent runs, up to 78K context, with zero errors.

## 6. Rules file for the agent

A short `AGENTS.md` (2.9K characters, one line per observed failure) cut tokens by 37 % and time by 25 % on a repeated game-building session, and removed the failures seen the day before. See [pi/](pi/), which also has a small Pi extension showing MTP acceptance live.

## Repository layout

```
bench/gpu/       GPU session scripts: downloads, KLD (stage 1), real benchmarks (stage 2), Mac speed, MTP+vision bench
bench/agents/    agent-harness runner: isolated HOME, sandbox profile, logging proxy, per-run memory log, queues, templates
tasks/           what the agent sees (smoke, agenda, bugfix, clickfix, tomlfix, mdfix)
graders/         what the agent never sees: hidden tests and grading scripts
results/quants/  KLD + benchmark tables, Mac speed CSV, dashboard
results/codemode/ per-run metadata, grades, patches, server logs
docs/fr/         reports (French), proposals, multi-model analyses of the results
docs/community-posts/  what was posted to the Unsloth HF discussions and llama.cpp Show and tell
```

## Reproducing

1. Get llama.cpp b13005 and the three files above (`hf download unsloth/Qwen4-35B-A3B-GGUF --revision 85a51187… --include …`, ~27.5 GB).
2. Start the server with the command above.
3. Agent runs: `bench/agents/run-one.sh ID TASK HARNESS TEMP EFFORT MINUTES` (Mac, one at a time) or `bench/agents/run-par.sh` (GPU, parallel slots through an SSH tunnel). Templates for each harness are in `bench/agents/templates/`.
   The scripts contain absolute paths (`/Users/you/...`): adjust them for your machine.
4. Grade: `graders/<task>/grade.sh <workdir>`.

## Caveats

- One laptop, one model, few repetitions (1–3 per cell). Speed points were measured once or twice each.
- The bugfix grader needs a headless Chrome reachable over CDP.
- Some benchmarks (AIME) are probably partly memorised by the model.
- The bench tasks were built by an LLM (Claude), so the bugs reflect what an LLM finds "subtle".

## License

Scripts, graders and docs: MIT (see [LICENSE](LICENSE)).
The task folders contain third-party code with injected bugs, each under its own license: click (BSD-3-Clause), tomlkit (MIT), Python-Markdown (BSD-3-Clause).
