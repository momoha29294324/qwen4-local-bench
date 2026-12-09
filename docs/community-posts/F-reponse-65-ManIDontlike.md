@ManIDontlike This matches what I found when I moved from short benchmarks to a long agentic task.

**Setup:** RTX PRO 6000, llama.cpp b13005, Pi as the agent harness, one ~40-minute coding task (write a CommonMark parser in Python from the spec, graded on hidden mutated spec tests, 0–100), 6 runs per quant, temp 1.0, thinking high, 128K, same IQ4_NL engram for every quant.

| Quant | KLD vs BF16 | Mean score | Runs > 0 | Scores |
|---|---|---|---|---|
| BF16 | 0 | 43.1 | 4/6 | 0 · 60 · 71 · 67 · 0 · 60 |
| GSQ-RCO-IQ3_XXS | 0.129 | 35.2 | 4/6 | 59 · 0 · 47 · 0 · 64 · 41 |
| UD-Q4_K_XL | 0.050 | 33.7 | 4/6 | 47 · 28 · 0 · 60 · 0 · 67 |
| UD-IQ2_M | 0.110 | **6.6** | 2/6 | 0 · 0 · 30 · 0 · 0 · 9 |

1. **Short benchmarks hide it.** On MMLU-Pro / HumanEval+ etc., IQ2_M was 0.6 points under BF16 (see the post above). On this long task it collapses.
2. **KLD doesn't predict it either.** IQ2_M has a *lower* KLD than the GSQ IQ3_XXS (0.110 vs 0.129), yet scores 6.6 vs 35.2. In the logs, IQ2_M never made a single targeted edit in 6 runs: it writes the whole file once and never fixes it.
3. **In my data it's not the IQ format itself.** The GSQ IQ3_XXS is on par with Q4_K_XL. The cliff looks like the 2-bit floor. I haven't tested IQ4_XS, so your 6/7 vs 1/7 gap is new to me.
4. **Overthinking isn't only a quantization artifact.** Reasoning is 70–99% of output tokens for every quant, BF16 included, and even BF16 had runs that planned until the budget ran out and never wrote code. Quantization seems to make it worse, not create it.

With 6–7 runs per config the variance is huge (same config: 0 to 71), so I'd treat all of this as directional.
