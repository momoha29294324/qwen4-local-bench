Some low-bit numbers, since I measured exactly this on a rented RTX PRO 6000 with llama.cpp. Every quant ran with KV q4_0 and the same IQ4_NL engram file, thinking effort high, temp 0.6, and identical questions. 95% Wilson CIs are in brackets.

| | UD-IQ2_M | UD-Q2_K_XL | UD-IQ3_XXS | UD-IQ3_S |
|---|---|---|---|---|
| Trunk size | 15.1 GB | 16.2 GB | 17.2 GB | 18.3 GB |
| KLD vs Q8_0 trunk + BF16 engram (avg of 7 text types) | 0.110 | 0.099 | 0.081 | 0.074 |
| Same top-1 token | 91.2% | 91.8% | 92.8% | 93.0% |
| MMLU-Pro EN (280) | 82.9 [78.0–86.8] | 81.4 [76.5–85.5] | 85.0 [80.3–88.7] | 82.1 [77.2–86.2] |
| MMLU-ProX FR (same 280, translated) | 80.4 | 81.8 | 79.6 | 80.7 |
| HumanEval+ (164) | 92.1 [86.9–95.3] | 91.5 | 90.2 | 90.9 |
| IFEval (300) | 80.0 [75.1–84.1] | 81.7 | 83.0 [78.3–86.8] | 78.7 |
| AIME 24+25 (60, probably partly memorized) | 78.3 | 83.3 | 81.7 | 81.7 |
| Long context: 16 docs of 99–111K tokens, 5 trap questions each | 100 | 100 | 98.8 | 100 |
| MMStar (60) | 86.7 | 85.0 | 88.3 | 86.7 |
| VisualWebBench (120) | 95.8 | 96.7 | 94.2 | 95.0 |

KLD ranks them in the expected order, but on real tasks every difference sits inside the CIs (about ±4–5 points at n=280). Down to IQ2_M, I couldn't measure a task-level loss. For reference, UD-IQ4_XS scored a KLD of 0.064.

Other things from the same setup:
- **KV cache:** q4_0 / q8_0 / f16 gave a KLD of 0.081 / 0.079 / 0.078, so q4 is nearly free.
- **Engram precision (Q8_0 trunk):** Q8 0.035, Q5_1 0.036, IQ4_NL 0.041, MXFP4 0.044, SignedQ2_0 0.095, Q1_0 0.173.
- **SignedQ2 engram (5.8 GB) on the IQ3_XXS trunk:** KLD 0.119, about 4× worse on code. HumanEval+ didn't change, IFEval was the lowest, and on my Mac the speed gain was negligible.
- **Reasoning effort:** `low` used about half the tokens for −2.6 points on average (MMLU-Pro 81.4 vs 85.0, IFEval 80.0 vs 83.0, HumanEval+ 89.0 vs 90.2). `xhigh` ≈ `high`. Temp 1.0 did worse than 0.6 (MMLU-Pro 79.3, IFEval 76.7).
- **Other low-bit GGUFs, same KLD test only (no task benchmarks):** KarLexAI KLX IQ2_S 0.125 and IQ1_M 0.189, APEX MiniPlus V3 0.137 and NanoPlus V3 0.247, ggml Q2_K 0.178, aretaic 19 GiB 0.222, Synchopate MaxQ-16GB 0.30–0.32.
- **6 active experts instead of 8 (IQ3_XXS):** KLD 0.137.

On a 24 GB M5 MacBook, UD-IQ2_M is now my daily driver: 128K, MTP + vision, ~40 tok/s. The config is in #44.
