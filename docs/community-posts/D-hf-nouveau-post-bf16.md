**Title:** Quants vs the real BF16: KLD curve (IQ2_XXS → Q5_K_XL), BF16 benchmarks, and Mac speeds with Splash + DFlash2

In #30 I compared quants against a Q8_0 trunk + BF16 engram and assumed that was close enough to lossless. I went back with the actual BF16 as the reference. The ranking didn't change, but a few things did, and I now have BF16 benchmark scores to compare against.

**Setup:** RTX PRO 6000, llama.cpp b13005, repo revision `85a5118`. Reference = BF16 trunk + BF16 engram (`--ple`, `-ot per_layer_token_embd=CPU`), f16 KV. Every quant below uses the IQ4_NL engram and KV q4_0 (my 128K setup). KLD is the mean over 7 text types (~200K tokens): French wiki, French business text, Python, web code, agent transcripts, and two 32K-context documents (French, code).

**Controls first**

| Run vs BF16 | Mean KLD | Note |
|---|---|---|
| BF16 again | 0.0000 | the measurement is deterministic |
| BF16 + KV q4_0 | 0.031 | 0.108 on agent transcripts |
| Q8_0 trunk + BF16 engram, f16 KV (my old reference) | 0.029 | so it wasn't lossless |

The errors don't add up: in #30, KV q4_0 only added +0.003 on top of IQ3_XXS (0.081 vs 0.078). On a clean BF16 it costs 0.031. Either way, my old numbers in #30 hold up against BF16 (IQ2_M: 0.110 in both).

**The curve (IQ4_NL engram, KV q4_0)**

| Quant | Trunk | Mean KLD | Same top-1 |
|---|---|---|---|
| Q8_0 | 38.2 GB | 0.043 | 95.3% |
| UD-Q5_K_XL | 27.8 GB | 0.045 | 95.1% |
| UD-Q4_K_XL | 24.7 GB | 0.050 | 94.6% |
| UD-IQ4_XS | 20.5 GB | 0.063 | 93.9% |
| UD-Q3_K_XL | 19.4 GB | 0.067 | 93.4% |
| UD-IQ3_XXS | 17.2 GB | 0.080 | 92.8% |
| UD-IQ2_M | 15.1 GB | 0.110 | 91.1% |
| UD-IQ2_XXS | 11.9 GB | 0.198 | 88.0% |

The knee is around Q4_K_XL: Q5 and Q8 barely improve on it. IQ2_XXS falls off a cliff.

**BF16 on real tasks** (same questions and settings as #30: thinking high, temp 0.6, 95% CIs about ±4–5 points at n=280)

| | BF16 | UD-IQ2_M | UD-IQ3_XXS |
|---|---|---|---|
| Long context (16 docs, 99–111K tokens) | 100 | 100 | 98.8 |
| MMLU-Pro EN (280) | 83.9 | 82.9 | 85.0 |
| MMLU-ProX FR (same 280) | 82.5 | 80.4 | 79.6 |
| AIME 24+25 (60) | 80.0 | 78.3 | 81.7 |
| HumanEval+ (164) | 90.2 | 92.1 | 90.2 |
| IFEval (300) | 81.0 | 80.0 | 83.0 |
| VisualWebBench (120) | 95.0 | 95.8 | 94.2 |
| MMStar (60) | 88.3 | 86.7 | 88.3 |
| Average | 87.6 | 87.0 | 87.6 |

A 15 GB IQ2_M trunk lands 0.6 points under BF16 on average, and every difference sits inside the CIs. These are short, well-defined tasks. A 1–2 point loss would be invisible at this n, and long agentic sessions could still show something these don't.

**Speed on a 24 GB M5 MacBook with Splash 1.7.7 + DFlash2** (128K context, Splash defaults: int8 KV, experts streamed from the SSD when they don't fit)

| Trunk | Experts resident | Decode (avg of 2K/2K/48K/96K) | Prefill |
|---|---|---|---|
| UD-IQ2_M | 74% | ~69 tok/s | 1,100–1,280 tok/s |
| UD-Q3_K_XL | 52% | ~52 tok/s | 1,100–1,240 tok/s |
| UD-IQ4_XS | 53% | ~45 tok/s | 790–1,060 tok/s |
| UD-Q4_K_XL | 41% | ~42 tok/s | 860–1,220 tok/s |

One run per point, and DFlash2 acceptance swung from 19% to 73% between prompts, so treat ±5 tok/s as noise. Expert streaming holds up well: Q4_K_XL with only 41% of its experts in RAM still decodes as fast as my old llama.cpp IQ2_M + MTP setup did (#44). IQ4_XS wasn't faster than Q4_K_XL here, so on Splash I'd skip it.

One Splash gotcha on macOS: the first launch of a new quant can fail with `resolved model file changed: config.json`. macOS adds a `com.apple.provenance` xattr to the freshly written metadata a few seconds later, which changes its ctime. A second launch works.

**What I'm running:** UD-IQ2_M + Splash + DFlash2. On 24 GB I couldn't measure a quality loss vs BF16, and it's ~65% faster than Q4_K_XL. With more RAM I'd go Q4_K_XL.
