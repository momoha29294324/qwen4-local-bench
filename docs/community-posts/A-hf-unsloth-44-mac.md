Here's a 24 GB data point for your question: MacBook M5 24 GB, llama.cpp b13005 (Metal), 128K context.

On 24 GB, lazy-loading the engram isn't optional: trunk + engram = 26.6 GB. The measured cost is small, though: engram reads are about 3% of decode time. Prefill pulls engram pages roughly in proportion to the prompt: ~0.4 GB of SSD reads for a 2K prompt, 8–9 GB at 48K, ~16 GB at 98K.

What took me from ~30 to ~40 tok/s at long context was a smaller trunk plus MTP:

| Config (128K ctx, KV q4_0) | 2K | 48K | 98K |
|---|---|---|---|
| UD-IQ3_XXS, no MTP | 32.7 | 31.2 | 29.4 |
| UD-IQ2_M, no MTP | 38.2 | 35.2 | 33.2 |
| UD-IQ2_M + MTP depth 1 | 39–41 | 40–43 | 42–44 |
| UD-IQ2_M + MTP + mmproj-F16 on CPU | 39–41 | 41 | 44 |

Decode tok/s, 256-token generations, uncached prompts. The MTP rows have 2–6 runs per point over two sessions. Prefill is ~495 tok/s at 2K, ~415 at 48K and ~392 at 98K.

Notes:
- MTP acceptance was 55–67% on most prompts and 96% on one very repetitive 98K prompt, which inflates that column. Expect ~40 tok/s in real use. Depth 2 and 3 were slower than depth 1.
- UD-IQ3_XXS + MTP at 128K crashed on Metal on the first 2K prompt (compute error). UD-Q2_K_XL + MTP ran, but it hit memory pressure (swap) and ended up slower than without MTP. UD-IQ2_M is the one that leaves enough headroom. Turning vision on took free RAM from 13% to 10%, with zero swap-outs.
- Is IQ2_M dumber? I ran KLD and real benchmarks on a rented RTX PRO 6000 (thinking on, same questions for every quant). No difference vs IQ3_XXS outside the 95% CIs. Numbers are in #30.

```
llama-server -m UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf \
  --ple UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf \
  -c 131072 -ctk q4_0 -ctv q4_0 -fa on -lzm on -ngl all -np 1 \
  -cram 0 -ub 256 --fit off \
  --spec-type draft-mtp --spec-draft-n-max 1 \
  --mmproj mmproj-F16.gguf --no-mmproj-offload --image-max-tokens 1024 \
  --temp 0.6 --top-p 0.95 --top-k 20 \
  --chat-template-kwargs '{"reasoning_effort":"high"}'
```

- `--ple` points at part 2 (the IQ4_NL engram) of UD-IQ3_XXS: the IQ2_M trunk runs fine with it, so I keep one engram file on disk for every trunk I test.
- `-cram 0`: otherwise llama-server holds up to 8 GB of RAM for its prompt cache.
- `-ub 256`: without it, long-prompt prefill overflowed GPU memory.
- Close heavy apps. With browsers and the rest open I was at ~25 tok/s.
