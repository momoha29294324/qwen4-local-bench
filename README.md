<p align="center"><img src="assets/banner.png" alt="qwen4-local-bench" width="100%"></p>

# qwen4-local-bench

**Running Qwen4-35B-A3B as a daily coding agent on a 24 GB MacBook — what quant, what settings, which agent harness, and whether "code mode" helps.**

Everything here was measured, not guessed: KL-divergence against a Q8/BF16 reference on rented GPUs, real benchmarks with reasoning on, speed on the actual laptop, and agent runs graded by hidden test suites the model never sees.

> Notes and raw reports are in French (`docs/fr/`); this README is the English summary.

## Current setup — Splash + DFlash2

On 2026-12-12 we switched to [Swift Qwen4](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B) GSQ-RCO-IQ3_XXS on Splash 1.8.0 with Inco DFlash2 and an SSD-backed Q8 n-gram table. The daily context remains configurable. At **256K** on the 24 GB M5, Swift scored **64.6 and 77.6** on cmark with high effort, versus **37.4** in one xhigh run. [Protocol, limitations and per-run data](results/swift-2026-12-12/).

### Previous setup

**On 2026-12-08 the daily trunk was ISTA-DASLab's GSQ-RCO-IQ3_XXS on Splash 1.7.8 + DFlash2** (128K, vision off by default, temperature 1.0, `--strict-thinking`), with **Pi 1.8 without code mode** and two small extensions (syntax check after every write/edit, 120 s default bash timeout). GSQ runs as fast as UD-IQ2_M on the 24 GB M5 (~60–66 tok/s) and is far stronger on long agentic work ([section 10](#10-long-agentic-task-across-quants-gpu-sessions-34)). The earlier switch from llama.cpp to Splash took the 98,304-token request from **255.5 s to 104.27 s** (prefill **394 → 976 tok/s**). See the [full engine comparison](#7-splash--dflash2-vs-llamacpp--mtp) and the [Hugging Face discussion](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/96).

## Original llama.cpp baseline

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

> **Update (session 2):** this stage used a Q8_0 trunk + BF16 PLE as the reference, which turned out not to be lossless (KLD 0.029 vs the real BF16). The ranking holds against BF16; see [section 8](#8-against-the-real-bf16-session-2) for the BF16-referenced curve and BF16 benchmark scores.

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

## 7. Splash + DFlash2 vs llama.cpp + MTP

Same 24 GB M5 MacBook, Unsloth UD-IQ2_M trunk, and 11.5 GB IQ4_NL engram streamed from SSD. Both had a 131,072-token context window and the F16 vision projector loaded. Speed requests were text-only, used the same corpus with no prompt cache reuse, and generated 256 tokens at temperature 0.6, top-p 0.95 and top-k 20.

| Input tokens | Prefill, llama.cpp → Splash (tok/s) | Decode, llama.cpp → Splash (tok/s) | Wall time, llama.cpp → Splash |
|---|---:|---:|---:|
| 2,048 (2 runs each) | 496–497 → 1,032–1,204 | 39.2–41.0 → 52.6–57.0 | 10.3–10.7 s → 6.47–6.57 s |
| 49,152 (1 run each) | 418 → 1,020 | 40.9 → 43.2 | 123.8 s → 54.12 s |
| 98,304 (1 run each) | 394 → 976 | 44.1 → 72.2 | 255.5 s → 104.27 s |

- **llama.cpp b13005 (Metal)** used native MTP depth 1, a `q4_0` KV cache, lazy engram loading and the vision projector on CPU. [Launch command](#original-llamacpp-baseline)
- **Splash 1.7.7 (Metal)** used the [RadixArk Qwen4 DFlash2 draft](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2), its default int8 KV cache, automatic expert residency and a 4 GiB SSD cache budget. Splash reported 74% of experts resident at startup. Observed swap usage stayed at about 436 MiB across the speed runs.

The 98K passage is repetitive and favorable to speculative decoding. At 49K, the decode rates were close and Splash still saved about 70 seconds end to end. The engines report prefill over slightly different intervals. Wall time is the most directly comparable number.

**Pi 1.8 on `mdfix`.** One Splash run scored **29/29 in 6 min 44 s** at **67.7 decode tok/s**, with 23 requests and 15,428 output tokens. The three earlier llama.cpp runs scored **29/29** with a median of **9 min 41 s**, 36 requests and 21,528 output tokens. Both used high reasoning effort, with vision and code mode off. Pi consulted upstream Python-Markdown sources in the Splash and llama.cpp runs. The diff exposed the injected bug edits, so the scores show the patches passed the grader and the elapsed times include each run's own tool use.

[Raw speed measurements](results/splash/mac-speed.csv) · [Qwen discussion #96](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/96) · [Unsloth discussion #44](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/discussions/44#6b155bb993520a3c6db4e5a3)

## 8. Against the real BF16 (session 2)

One RTX PRO 6000, llama.cpp b13005, same repo revision. Reference = BF16 trunk + BF16 engram (`--ple`, `-ot per_layer_token_embd=CPU`), f16 KV. Quants use the IQ4_NL engram and KV `q4_0`. Same 7-text corpus as stage 1. Scripts: [`session2.sh`](bench/gpu/session2.sh), [`candidates2.tsv`](bench/gpu/kld/candidates2.tsv).

**Controls**

| Run vs BF16 | Mean KLD |
|---|---|
| BF16 again | 0.0000 (deterministic) |
| BF16 + KV `q4_0` | 0.031 (0.108 on agent traffic) |
| Q8_0 trunk + BF16 engram, f16 KV (stage 1 reference) | 0.029 |

The errors don't add up: KV `q4_0` costs 0.031 on clean BF16 weights but only +0.003 on top of UD-IQ3_XXS (stage 1).

**The curve** ([full table](results/quants-bf16/kld-table.md))

| Quant | Trunk | Mean KLD | Same top-1 |
|---|---|---|---|
| Q8_0 | 38.2 GB | 0.043 | 95.3 % |
| UD-Q5_K_XL | 27.8 GB | 0.045 | 95.1 % |
| UD-Q4_K_XL | 24.7 GB | 0.050 | 94.6 % |
| UD-IQ4_XS | 20.5 GB | 0.063 | 93.9 % |
| UD-Q3_K_XL | 19.4 GB | 0.067 | 93.4 % |
| UD-IQ3_XXS | 17.2 GB | 0.080 | 92.8 % |
| **UD-IQ2_M** | **15.1 GB** | **0.110** | **91.1 %** |
| UD-IQ2_XXS | 11.9 GB | 0.198 | 88.0 % |

**BF16 on real tasks** (same questions and settings as stage 2; [table](results/quants-bf16/bench2-table.md), [raw answers](results/quants-bf16/bench2-raw/bf16.jsonl))

| | BF16 | UD-IQ2_M | UD-IQ3_XXS |
|---|---|---|---|
| Long context (16 × 99–111K) | 100 | 100 | 98.8 |
| MMLU-Pro EN (280) | 83.9 | 82.9 | 85.0 |
| MMLU-ProX FR (280) | 82.5 | 80.4 | 79.6 |
| AIME 24+25 (60) | 80.0 | 78.3 | 81.7 |
| HumanEval+ (164) | 90.2 | 92.1 | 90.2 |
| IFEval (300) | 81.0 | 80.0 | 83.0 |
| VisualWebBench (120) | 95.0 | 95.8 | 94.2 |
| MMStar (60) | 88.3 | 86.7 | 88.3 |
| **Average** | **87.6** | **87.0** | **87.6** |

UD-IQ2_M lands 0.6 points under BF16 on average, every difference inside the ~±5-point CIs. A 1–2 point loss would be invisible at this n, and long agentic sessions could still show something these short tasks don't. The Q3/Q4 benchmarks were skipped: they could only land inside the same margin.

**Speed of each trunk on the Mac under Splash 1.7.7 + DFlash2** (128K, int8 KV, experts streamed from SSD; one run per point, [raw](results/splash/quant-speed.jsonl), [script](bench/splash/bench-quants.py))

| Trunk | Experts resident | Decode, avg of 2K/2K/48K/96K | Prefill |
|---|---|---|---|
| **UD-IQ2_M** | 74 % | **~69 tok/s** | 1,100–1,280 tok/s |
| UD-Q3_K_XL | 52 % | ~52 tok/s | 1,100–1,240 tok/s |
| UD-IQ4_XS | 53 % | ~45 tok/s | 790–1,060 tok/s |
| UD-Q4_K_XL | 41 % | ~42 tok/s | 860–1,220 tok/s |

DFlash2 acceptance swung from 19 % to 73 % between prompts: treat ±5 tok/s as noise. IQ4_XS was no faster than Q4_K_XL. On macOS the first Splash launch of a new quant can fail with `resolved model file changed: config.json` (macOS adds `com.apple.provenance` a few seconds after the metadata is written); a second launch works, and the script retries.

**Verdict:** on 24 GB, UD-IQ2_M + Splash + DFlash2 stays the daily driver: no measurable task loss vs BF16, ~65 % faster than Q4_K_XL. With more RAM, Q4_K_XL (the KLD knee) is the pick. [Unsloth discussion #65](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/discussions/65)

## 9. The "sieve" night — cmark, one run per setting (Splash, Mac)

**Task:** write a CommonMark 0.31.2 → HTML converter from scratch in pure Python (`cmark`), 40 minutes, graded on hidden tests (the spec examples with mutated text, 652 cases). Same model and quant as the daily setup: UD-IQ2_M + IQ3_XXS PLE, Splash 1.7.7 + DFlash2, 128K, temperature 1.0 unless noted. Haiku 5.5 (Claude Code) scores 100 on this task in 7 min, and the day-before Qwen4 reference run scored 52.3.

| Run | Setting | Score |
|---|---|---|
| N-R0 | Pi code mode, high (reference, re-run) | **0** |
| N-B1 | Pi code mode, low | **0** |
| N-C1 | Pi code mode, thinking off (t=0.7) | **0** |
| N-T1 | Pi code mode, high, thinking budget 8192 | **60.9** |
| N-T1b | same, repeated | 47.7 |
| N-T2 | Pi code mode, high, thinking budget 4096 | **0** |
| N-E1 | Pi code mode, high, t=0.8 | 53.6 |
| **N-D1** | **Pi without code mode, high** | **58.4** |
| **N-D2** | **Pi without code mode, low** | **57.7** |
| N-K1 / N-K2 | Claude Code, high / low | 34.7 / 34.4 |
| N-X1 | Codex, high | 40.4 |
| N-Q1 | Qwen Code, high | **0** |

Speed was flat across settings: **70–78 tok/s median decode, 105–151 peaks, ~3 tokens accepted per DFlash cycle (~30 %)** over 8 hours ([runs.csv](results/tamis/runs.csv), [night.log](results/tamis/night.log)). N-C1's 168 tok/s is a loop (the same 1,103-token write repeated ~120 times), not real speed.

**Why runs failed** (from the logs):
- **Code mode `only`:** Pi has to push every file through a JS script, so 40 KB of Python ends up inside JS strings. Up to 8 scripts per run died on `expecting ';' at codemode.js`. The model also split the parser into `_part2.py`, `_part3.py`, `patch2.py`… and never wired them back into `to_html` (N-R0, N-T2), or never wrote `cmark.py` at all (N-B1).
- **Over-planning:** Qwen Code read 26 files, then spent one request thinking up to the 65,536-token cap and never wrote a line (N-Q1).
- **Thinking off:** broken code (`re import re`), rewritten identically in a loop (N-C1).
- **Heavier harnesses** (Claude Code, Codex) produced working code but ran the tests only 29–40 times. They used a few 30–48K-token rewrites instead of small fixes. Pi without code mode ran the tests 200–300 times.

**What helped:** plain tools (Pi without code mode was the only setting with no zero), and forcing the model to write early (an 8192-token thinking budget; 4096 was too short). Effort `low` cost almost nothing without code mode.

**Caveat:** mostly one run per setting, and the same config scored 60.9 then 47.7. A follow-up night repeats Pi without code mode × {high, low, high+8192, low+8192} × 3 ([queue-tri.txt](bench/agents/queue-tri.txt)).

**Splash gotchas found along the way:** Qwen4 has no `medium` effort, and Splash silently serves it as `high` ([incoai/splash#1067](https://github.com/incoai/splash/issues/1067)). `--thinking-end-text` must end with `</think>`. Temperature 0.6 produced a reasoning loop in agent use, while 0.8–1.0 were fine.

**Decision:** the daily agent is now **Pi without code mode** at **temperature 1.0**. Code mode is kept for pure exploration tasks only.

## 10. Long agentic task across quants (GPU, sessions 3–4)

Same cmark task as section 9 (CommonMark → HTML in pure Python, hidden mutated spec tests, 0–100), **6 runs per config** on an RTX PRO 6000 with llama.cpp b13005, Pi 1.8 without code mode, temperature 1.0, thinking high, 128K, the same IQ4_NL PLE table for every trunk. The 40-minute budget is simulated Mac time: the proxy converts each request's tokens into what the M5 would have taken (prefill 1,100 tok/s, reasoning 68 tok/s, other output 105 tok/s) and stops the run when the Mac clock reaches 40 min ([proxy.mjs](bench/agents/proxy.mjs), `MAC_CLOCK_FILE`).

| Config | KLD vs BF16 | Mean | Runs > 0 | Scores |
|---|---|---|---|---|
| BF16 | 0 | **43.1** | 4/6 | 0 · 60.7 · 70.7 · 67.4 · 0 · 59.7 |
| GSQ-RCO-IQ3_XXS | 0.129 | 35.2 | 4/6 | 58.9 · 0 · 47.3 · 0 · 64.2 · 41.1 |
| UD-Q4_K_XL | 0.050 | 33.7 | 4/6 | 47.2 · 27.7 · 0 · 60.0 · 0 · 67.2 |
| UD-IQ2_M + Pi-LoRA | — | 23.8 | 4/6 | 35.8 · 29.7 · 0 · 0 · 20.6 · 56.8 |
| UD-IQ2_M | 0.110 | **6.6** | 2/6 | 0 · 0 · 30.3 · 0 · 0 · 9.4 |

Per-run turns, edits and reasoning share: [results/gpu-cmark/runs.csv](results/gpu-cmark/runs.csv). (GSQ + Pi-LoRA scored 9.3 but ran with MTP on, so it is left out.)

- **Short benchmarks hide the 2-bit cliff.** IQ2_M was 0.6 points under BF16 on MMLU-Pro / HumanEval+ ([section 8](#8-against-the-real-bf16-session-2)), but collapses on a 40-minute task.
- **KLD does not predict it.** IQ2_M has a lower KLD than the GSQ IQ3_XXS and scores 6.6 vs 35.2. The IQ format itself is not the problem: GSQ IQ3_XXS ≈ Q4_K_XL.
- **What the logs show:** IQ2_M never made a single `edit` call in 6 runs. It writes ~1,500 lines in one go and never fixes them, so one syntax error means 0. With the [AtomicChat Pi-LoRA](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Pi-LoRA) the same trunk iterates (edits in 3/6 runs, several writes, reasoning 73–84 % instead of 87–96 %): the LoRA teaches the workflow, not knowledge.
- **Two failure modes in every config, BF16 included:** planning until the budget runs out without writing the file (1–2 runs in 6), and a big file never imported that fails on a syntax error. Reasoning is 70–99 % of output tokens everywhere. The best runs all make ~10–20 targeted edits.
- **Variance is huge** (same config: 0 to 71). Treat differences under ~10 points as noise.

## 11. Terminal-Bench pilot, temperature 0.8 and a syntax-check extension (Mac, night of 2026-12-08)

All on the daily setup (GSQ, Splash 1.7.8, Pi without code mode) on the 24 GB M5. Log: [results/night-2026-12-08/night.log](results/night-2026-12-08/night.log). Scripts: [bench/tbench/](bench/tbench/).

**cmark, 40 min each** ([cmark-runs.csv](results/night-2026-12-08/cmark-runs.csv)):

| Setting | Scores | Mean | Weighted decode |
|---|---|---|---|
| temp 1.0 (reference runs) | 51.6 · 72.2 | 61.9 | 70–72 tok/s |
| temp 0.8 | 43.8 · 50.0 · 64.5 | 52.8 | 78–83 tok/s |
| temp 1.0 + syntax check after each write/edit | **74.7** · 61.0 | **67.9** | 76–78 tok/s |

- **Temperature 0.8 is not worth it.** A short speed test had shown +24 %, but on real runs the temp 1.0 runs of the same night were just as fast, and scores dropped. No loops, though.
- **The syntax check caught 12 syntax errors** (8 + 4) that the model fixed on the spot, and gave the best Mac cmark score so far. It is [verif-python.ts](bench/agents/templates/pi18pc/.pi/agent/extensions/verif-python.ts) (Python only); the daily Pi already had the broader [verif-auto.ts](pi/extensions/verif-auto.ts). **Lesson: earlier bench templates ran a bare Pi without the daily extensions.**

**Terminal-Bench 2.0, 20 of the 89 tasks** via [Harbor](https://github.com/harbor-framework/harbor) 0.28 with its Pi adapter, Qwen served from the Mac, Docker Desktop on the same Mac (x86 images emulated), **agent timeout × 2** ([terminal-bench-20-tasks.csv](results/night-2026-12-08/terminal-bench-20-tasks.csv)):

| | Score |
|---|---|
| With timeout × 2 | **16/20** |
| Within the official timeout | **14/20** |

⚠️ **This is not a Terminal-Bench score.** The 20 tasks were all 4 "easy" ones and 16 lighter "medium" ones; none of the 30 "hard" tasks ran. Many wins took under a minute with little reasoning (e.g. recovering an XOR-scrambled SQLite WAL, extracting a secret from a binary, a Coq proof). **Two of the four failures were false claims of verification:** the model reported the nginx and OpenSSL setups as "verified", and the official tests disagreed.

**Next:** a full run of the 87 tasks that fit in 7 GB (the two 8 GB tasks are skipped), Docker on a separate x86 Linux box and Qwen on the Mac over Tailscale, with the official timeout and the daily Pi extensions loaded through a small Harbor agent subclass ([pi_maison.py](bench/tbench/pi_maison.py), [lancer.sh](bench/tbench/lancer.sh), [nuit-tb-moserver.sh](bench/tbench/nuit-tb-moserver.sh)).

## Repository layout

```
bench/gpu/       GPU session scripts: downloads, KLD (stage 1), real benchmarks (stage 2), Mac speed, MTP+vision bench
bench/agents/    agent-harness runner: isolated HOME, sandbox profile, logging proxy, per-run memory log, queues, templates
tasks/           what the agent sees (smoke, agenda, bugfix, clickfix, tomlfix, mdfix)
graders/         what the agent never sees: hidden tests and grading scripts
results/quants/  KLD + benchmark tables, Mac speed CSV, dashboard
results/splash/   paired Mac engine speed measurements, speed of each trunk under Splash
results/quants-bf16/ KLD and benchmarks against the real BF16 (session 2)
bench/splash/    Splash speed script for several trunks
bench/tbench/    Terminal-Bench via Harbor: night scripts, Pi agent subclass with the daily extensions
results/gpu-cmark/  cmark × 6 per quant on GPU (sessions 3–4)
results/night-2026-12-08/  cmark temp 0.8 / syntax check, Terminal-Bench 20-task pilot
pi/extensions/   Pi extensions used daily (MTP stats, syntax check, bash timeout)
results/codemode/ per-run metadata, grades, patches, server logs
docs/fr/         reports (French), proposals, multi-model analyses of the results
docs/community-posts/  what was posted to the Unsloth HF discussions and llama.cpp Show and tell
```

## Reproducing

For the original llama.cpp benchmark:

1. Get llama.cpp b13005 and the three files above (`hf download unsloth/Qwen4-35B-A3B-GGUF --revision 85a51187… --include …`, ~27.5 GB).
2. Start the server with the command above.
3. Agent runs: `bench/agents/run-one.sh ID TASK HARNESS TEMP EFFORT MINUTES` (Mac, one at a time) or `bench/agents/run-par.sh` (GPU, parallel slots through an SSH tunnel). Templates for each harness are in `bench/agents/templates/`.
   The scripts contain absolute paths (`/Users/you/...`): adjust them for your machine.
4. Grade: `graders/<task>/grade.sh <workdir>`.

For the Splash comparison, use [Splash 1.7.7](https://github.com/incoai/splash/releases/tag/1.7.7), the local two-part UD-IQ2_M GGUF, the F16 projector and the RadixArk draft. Use the IQ2_M filename for both shards in the local model directory. The corresponding IQ3_XXS part 2 has the same content hash. Serve with `--max-context 131072 --max-cache-disk 4G` and set temperature, top-p and top-k as in section 7.

## Caveats

- One laptop, one model, few repetitions (1–3 per cell). Speed points were measured once or twice each.
- The bugfix grader needs a headless Chrome reachable over CDP.
- Some benchmarks (AIME) are probably partly memorised by the model.
- The bench tasks were built by an LLM (Claude), so the bugs reflect what an LLM finds "subtle".

## License

Scripts, graders and docs: MIT (see [LICENSE](LICENSE)).
The task folders contain third-party code with injected bugs, each under its own license: click (BSD-3-Clause), tomlkit (MIT), Python-Markdown (BSD-3-Clause).
