## Réponse dans #30

Follow-up: I re-ran this against the real BF16 instead of Q8_0 + BF16 engram, which turned out not to be lossless (KLD 0.029). The ranking holds, and I added Q3_K_XL → Q5_K_XL plus BF16 benchmark scores: IQ2_M is 0.6 points under BF16 on average, inside the CIs. Full tables: [LIEN DU NOUVEAU POST]

## Réponse dans #44

Update: I moved from llama.cpp + MTP to Splash 1.7.7 + DFlash2. Same IQ2_M trunk and IQ4_NL engram, now ~69 tok/s decode and ~1,200 tok/s prefill at 128K on the same 24 GB M5. Q3_K_XL and Q4_K_XL also run there with expert streaming (~52 and ~42 tok/s). Numbers and BF16 comparison: [LIEN DU NOUVEAU POST]
