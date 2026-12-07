# Candidate pipelines
1. Additive boost as written (leading): dense + BM25 union, min-max alpha 0.7, top-20, MiniLM sigmoid + 0.2 strand + 0.1 grade, top-k, greedy, refusal below tau.
2. Strand filter, then boost: compare off-strand rate and R@5 with candidate 1 on NaCCA dev, including cross-strand items.
3. Candidate 1 with a multilingual reranker: little gain on English, slower on the Pi.
First discriminating test (data before models): BM25 answer-picking on ARC dev. Challenge near chance, Easy well above.
