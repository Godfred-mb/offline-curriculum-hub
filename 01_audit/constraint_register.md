# Constraint register (summary; full table in the teardown report)
| ID | Constraint | Value | Status | Anchor |
|---|---|---|---|---|
| C01 | Golden QA size | 500 stated | REPORTED | Abstract, 4.1 |
| C04 | Settings | alpha 0.7, k1 1.2, b 0.75, w 0.2/0.1/0.1, stride 40-60, k 5-10 | REPORTED | 3.3-3.5, 4.9 |
| C05 | Unreported | chunk length, pool size, exact k, decoding, refusal threshold, seeds | NOT REPORTED | 3.2.3 |
| C07 | Hit rate | 74.00 -> 78.67 | REPORTED | Table 3 |
| C10 | R@1/5/10, NDCG@5 | .124/.344/.431/.336 -> .142/.373/.484/.368 | REPORTED | Table 5 |
| C14 | Qwen faithfulness | 72.00 / 72.67 / 83.00 | REPORTED | Table 3 |
| C17 | Latency (Qwen full) | 1.24 s (Table 3) vs 1.523 s (Table 12) | REPORTED | Tables 3, 12 |
| C23 | Human check | 120 responses, 2 teachers, kappa 0.714, mean 0.954 | REPORTED | 3.7.2, 4.6 |
| D1 | Evaluated N | every Table 3 rate is k/300 | DERIVED | reverse arithmetic |
| D2 | NDCG@5 bound | max 0.263 / 0.288 for one binary gold, reported 0.336 / 0.368 | DERIVED | reverse arithmetic |
| D3 | Human kappa | 0.714 needs exactly 3 disagreements in 120 | DERIVED | reverse arithmetic |
