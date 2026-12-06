**Title:** Qwen4-35B-A3B on a 24 GB M5 MacBook at 128K context: ~40 tok/s with UD-IQ2_M, lazy engram, MTP depth 1 and vision (Metal, b13005)

Sharing a Metal data point and a few MTP observations that might help others on 24 GB Apple Silicon.

**Setup:** MacBook M5, 24 GB unified memory, llama.cpp b13005, Unsloth UD-IQ2_M trunk + the IQ4_NL engram file loaded with `--ple` and `-lzm on` (read lazily from the SSD), 128K context, KV q4_0.

| Config (128K ctx, KV q4_0) | 2K | 48K | 98K |
|---|---|---|---|
| UD-IQ3_XXS, no MTP | 32.7 | 31.2 | 29.4 |
| UD-IQ2_M, no MTP | 38.2 | 35.2 | 33.2 |
| UD-IQ2_M + MTP depth 1 | 39–41 | 40–43 | 42–44 |
| UD-IQ2_M + MTP + mmproj-F16 (`--no-mmproj-offload`) | 39–41 | 41 | 44 |

Decode tok/s, 256-token generations, uncached prompts, 2–6 runs per point for the MTP rows.

**MTP observations (Metal):**
- With b13005, depth-1 acceptance went from 37% (build from the day before) to 67–68%. Most prompts land at 55–67%; one repetitive 98K prompt hit 96%. Depth 2 and 3 were slower than depth 1.
- UD-IQ3_XXS (17.2 GB trunk) + MTP at 128K q4_0 fails on the first 2K prompt with a compute error, presumably GPU memory. At 64K q8_0 it ran, then failed on a 48K prompt with `failed to process speculative batch`. UD-Q2_K_XL + MTP runs but swaps and ends up slower than without MTP. The 15.1 GB IQ2_M trunk is the one that leaves enough headroom.
- The engram costs about 3% of decode time when lazily read. Prefill SSD reads scale with the prompt: ~0.4 GB at 2K, 8–9 GB at 48K, ~16 GB at 98K. Prefill: ~495 / 415 / 392 tok/s at 2K / 48K / 98K.

**Quality:** I also ran KLD (25 trunk/engram combos vs Q8_0 + BF16 engram) and task benchmarks (MMLU-Pro, HumanEval+, IFEval, AIME, a 110K long-context test, MMStar, VisualWebBench) on a rented RTX PRO 6000. IQ2_M vs IQ3_XXS: no difference outside the 95% CIs. KV q4_0 costs almost nothing (KLD 0.081 vs 0.078 for f16). Full tables: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/discussions/30

```
llama-server -m Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf \
  --ple Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf \
  -c 131072 -ctk q4_0 -ctv q4_0 -fa on -lzm on -ngl all -np 1 -cram 0 -ub 256 --fit off \
  --spec-type draft-mtp --spec-draft-n-max 1 \
  --mmproj mmproj-F16.gguf --no-mmproj-offload --image-max-tokens 1024 \
  --temp 0.6 --top-p 0.95 --top-k 20 --chat-template-kwargs '{"reasoning_effort":"high"}'
```

I can share server logs from the IQ3_XXS + MTP failure if that's useful.
