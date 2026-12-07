# Known differences (what the rebuild and the matched comparator could not match)
| Item | Baseline | Ours | Why |
|---|---|---|---|
| Data | private Tanzanian corpus and Golden QA | ARC + NaCCA + teacher items | not released |
| Hardware | A100 GPU | Colab / laptop CPU and Raspberry Pi 5 | the study's question |
| Precision | full precision (implied) | Q4_K_M on the Pi | device constraint, logged as L4 full-precision vs Q4 gap on ARC |
| Evaluated N | 300 (derived) of 500 stated | all items, N from logs | reporting fault in the baseline |
| Hit rate | relevance rule not stated | Hit@k = Recall@k, binary gold | definition fault (F2) |
| L5c matched comparator | (n/a) | same generator, budget, k, prompt, decoding; only the boost removed | CHECK after dev selection |
