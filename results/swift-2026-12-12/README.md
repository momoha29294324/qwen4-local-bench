# Swift Qwen4 on cmark, 12 December 2026

On a 24 GB MacBook M5, **high averaged 71.1/100 across two runs**. The one xhigh run scored 37.4. The clearest difference was how early the agent tested its code. High first ran the full public suite at about 10:23 and 13:39. Xhigh waited until 38:42 of the 40 minutes.

| Effort | Final score | Modified examples /652 | Documents /60 | Peak public → final public /652 | Decode tok/s | Median prefill tok/s | Median tokens/cycle |
|---|---:|---:|---:|---:|---:|---:|---:|
| xhigh | 37.4 | 325 | 0 | 324 → 324 | 79.6 | 1,066 | 3.10 |
| high 1 | 64.6 | 554 | 2 | 622 → 554 | 74.5 | 1,017 | 3.40 |
| high 2 | 77.6 | 606 | 19 | 606 → 606 | 76.3 | 1,057 | 3.20 |

The grader used the final file at the deadline. The first high run regressed after a late edit. Regrading the second high run produced the same report. Each modified example contributes equally to 75% of the score. The remaining 25% comes from matching entire documents after HTML normalization.

## Protocol

- [UkisAI Swift Qwen4](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF), GSQ-RCO-IQ3_XXS first shard, SHA-256 `f16bc2bd2fec98d1b9157920e7d02cd7aa7aa5f6d7fa950d97e5a02ca3ec1a8c`. Both shards are required. The local second shard links to the shared Q8 n-gram table (21,760,487,616 bytes).
- Splash 1.8.0, Inco DFlash2, text only, 262,144 tokens, nvfp4 KV, bf16 state setting, 4 GiB SSD cache, temperature 1.0, top-p 0.95, top-k 20. The proxy and server used the same effort. No context compactions occurred.
- Fresh work directory and Pi home per trial. Pi 1.8 `pi18pc`, no code mode, Python syntax checks, 120 s default Bash timeout and a 2 GiB command memory monitor. Prompt: `Read TASK.md and do exactly what it asks.`
- [runs.csv](runs.csv) uses the first observed change in file size (5 s sampling) and the request producing the first public summary command. CPU is the server process group, where 100% is one CPU core. Swap is system-wide. Maximum input includes the final interrupted request. The individual stats files count completed requests only. Decode is weighted by generation time. Prefill uses requests with at least 1,000 fresh tokens. DFlash acceptance is estimated from (tokens per cycle − 1) / 7.
- Earlier 128K trials used different extensions or interventions and are outside this comparison. With only three 256K runs on one task, the results cannot establish a general advantage for high or isolate the effect of fine-tuning.

## Local setup

[swift-profile.sh](../../bench/splash/swift-profile.sh) sets environment variables for an existing local Splash installation. Source it and call `swift_profile standard` or `swift_profile heretic` inside a subshell. It expects two shards under `$LLM_MODELS_DIR/<variant>-GGUF/GSQ-RCO-IQ3_XXS/` (default root `~/llm-models`). Set the client context to 262144 too. The archived batch launcher may override model selection, so check the model name, context and effort in the server log.

The [OS-Software Heretic variant](https://huggingface.co/OS-Software/Swift-Qwen4-35B-A3B-Uncensored-Heretic-GGUF) passed a separate local loading and generation check. All cmark scores above are for standard Swift.
