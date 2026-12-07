# Ambiguity ledger (choices made where the paper is silent; each is set on dev and logged)
| Step | Paper | Our choice | Confidence |
|---|---|---|---|
| Chunk length | not given (stride 40-60) | 160 tokens, overlap 48 (test 128 / 192 on dev) | M |
| Pool sizes | not given | top-50 per retriever, union, rerank top-20 | M |
| Fusion gap | union has missing scores | compute both scores for every chunk in the union | M |
| Boost | subject, grade, language | strand + grade (language constant, English) | H |
| k | 5-10 deployed, 3 shown in Figure 3 | 3 or 5 on dev | M |
| Decoding | "fixed" | greedy, 256 new tokens | M |
| Refusal | filter exists, threshold not given | refuse if best reranker probability < tau (dev) | M |
| BM25 IDF | not given | ln(1 + (N - df + 0.5)/(df + 0.5)) | M |
| Latency | two tables disagree | request to last token, warm-up dropped, median and p95 | H |
