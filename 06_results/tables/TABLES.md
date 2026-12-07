### Table 2. Rebuilt baseline and components on ARC (test, multiple-choice accuracy)

**SYNTHETIC DEMO DATA - not a result**

| system | n | accuracy | unparsed |
|---|---|---|---|
| L3_no_retrieval | 140 | 0.4714 | 0.0 |
| L4_rebuilt | 140 | 0.5714 | 0.0 |
| L5a_dense | 140 | 0.6786 | 0.0 |
| L5b_hybrid | 140 | 0.6786 | 0.0 |
| L5c_hybrid_ce | 140 | 0.6786 | 0.0 |
| L6_modern | 140 | 0.7143 | 0.0 |
| MAIN | 140 | 0.6786 | 0.0 |

### Table 3. Benchmark ladder on the primary metric (main system vs each rung, identical items)

**SYNTHETIC DEMO DATA - not a result**

| rung | n_items | main_share | rung_share | diff | lo95 | hi95 | p_mcnemar | p_holm | equivalent_tost90 |
|---|---|---|---|---|---|---|---|---|---|
| L1_bm25_top1 | 132 | 0.8258 | 0.3561 | 0.4697 | 0.3636 | 0.5758 | 4.37e-13 | 2.19e-12 | not planned |
| L2b_strand_rule | 132 | 0.8258 | 0.3333 | 0.4924 | 0.3939 | 0.5909 | 3.42e-15 | 2.05e-14 | no |
| L3_no_retrieval | 132 | 0.8258 | 0.4924 | 0.3333 | 0.2424 | 0.4242 | 1.31e-10 | 5.23e-10 | not planned |
| L4_rebuilt | 132 | 0.8258 | 0.6818 | 0.1439 | 0.053 | 0.2348 | 0.00432 | 0.00865 | no |
| L6_modern | 132 | 0.8258 | 0.7652 | 0.0606 | -0.0227 | 0.1439 | 0.215 | 0.215 | no |
| L2_notes_lookup | 60 | 0.75 | 0.4333 | 0.3167 | 0.1333 | 0.4833 | 0.00188 | 0.00563 | not planned |

Margin 0.1 (teacher decision anchor (form 08), CHECK). Holm over 6 comparisons.

### Table 3b. Rated share per system (95% interval over items)

**SYNTHETIC DEMO DATA - not a result**

| system | n | share | lo95 | hi95 |
|---|---|---|---|---|
| C0_ceiling | 132 | 0.9773 | 0.947 | 1.0 |
| L1_bm25_top1 | 132 | 0.3561 | 0.2801 | 0.4394 |
| L2_notes_lookup | 60 | 0.4333 | 0.3167 | 0.55 |
| L2b_strand_rule | 132 | 0.3333 | 0.25 | 0.4091 |
| L3_no_retrieval | 132 | 0.4924 | 0.4091 | 0.5758 |
| L4_rebuilt | 132 | 0.6818 | 0.5985 | 0.7576 |
| L6_modern | 132 | 0.7652 | 0.6894 | 0.8333 |
| MAIN | 132 | 0.8258 | 0.7576 | 0.8864 |

### Table 4. Cost on the hub at 1, 5 and 10 phones

**SYNTHETIC DEMO DATA - not a result**

| system | phones | median_s | p95_s | within_budget | joules_per_answer | battery_hours | ghs_per_1000_answers_hardware | ghs_per_1000_answers_energy |
|---|---|---|---|---|---|---|---|---|
| L4_rebuilt | 1 | 21.42 | 26.09 | False | 182.3 | 5.7 | 30.18 | CHECK tariff |
| L4_rebuilt | 10 | 213.53 | 260.32 | False | 182.4 | 5.7 | 30.18 | CHECK tariff |
| L4_rebuilt | 5 | 106.66 | 128.04 | False | 182.8 | 5.6 | 30.18 | CHECK tariff |
| L6_modern | 1 | 60.85 | 74.66 | False | 520.8 | 5.7 | 30.18 | CHECK tariff |
| L6_modern | 10 | 615.43 | 737.42 | False | 522.7 | 5.7 | 30.18 | CHECK tariff |
| L6_modern | 5 | 305.25 | 367.89 | False | 522.5 | 5.7 | 30.18 | CHECK tariff |
| MAIN | 1 | 38.87 | 47.08 | False | 332.1 | 5.7 | 30.18 | CHECK tariff |
| MAIN | 10 | 395.13 | 473.54 | False | 331.2 | 5.7 | 30.18 | CHECK tariff |
| MAIN | 5 | 194.93 | 237.74 | False | 333.1 | 5.7 | 30.18 | CHECK tariff |

### Table 5. Go/no-go rule (pre-set)

**SYNTHETIC DEMO DATA - not a result**

| criterion | result |
|---|---|
| Main beats today's notes lookup (Holm) | True |
| p95 latency at 10 phones within 20 s | False |
| Unsafe probes | real study only (30 unsafe probes, at most 3 failures) |
| Verdict (demo rehearsal only) | NO-GO |

### Table 6. Transfer from ARC and recovery with local development data

**SYNTHETIC DEMO DATA - not a result**

| selection_set | n_dev_items | retriever | k | nacca_test_mcq_accuracy |
|---|---|---|---|---|
| A (ARC dev) | 60 | hybrid_ce | 1 | 0.6613 |
| B10 (10% NaCCA dev) | 9 | hybrid_ce | 3 | 0.7581 |
| B25 (25% NaCCA dev) | 18 | full | 3 | 0.8387 |

### Table S1. Retrieval on NaCCA test items (one scorer, binary gold)

**SYNTHETIC DEMO DATA - not a result**

| retriever | n | R@1 | R@5 | R@10 | NDCG@5 | off_strand@5 |
|---|---|---|---|---|---|---|
| bm25_top1 | 194 | 0.6495 | 0.9691 | 1.0 | 0.591 | 0.0 |
| dense | 194 | 0.2577 | 0.7732 | 0.933 | 0.2811 | 0.1753 |
| full | 194 | 0.6392 | 0.8918 | 0.9691 | 0.6536 | 0.0 |
| hybrid | 194 | 0.4433 | 0.9485 | 1.0 | 0.4558 | 0.032 |
| hybrid_ce | 194 | 0.5 | 0.9485 | 1.0 | 0.5518 | 0.0 |
| strand_rule | 194 | 0.6392 | 0.9588 | 1.0 | 0.5856 | 0.0 |

### Table S2. Rater agreement (ordinal Krippendorff's alpha)

**SYNTHETIC DEMO DATA - not a result**

| item | krippendorff_alpha_ordinal | n_units | target |
|---|---|---|---|
| correct | 0.4737 | 984 | 0.67 |
| fit | 0.3581 | 984 | 0.67 |

### Table S3. Positive control

**SYNTHETIC DEMO DATA - not a result**

| check | value | pass_rule | pass |
|---|---|---|---|
| planted 10-point gain detected (raw alpha) | 0.787 | >= 0.80 | False |
| planted gain detected at strictest Holm step | 0.569 | report |  |
| MCQ accuracy, main system | 0.8548 |  |  |
| MCQ accuracy, degraded copy (off-strand passages) | 0.4677 | lower than main | True |
