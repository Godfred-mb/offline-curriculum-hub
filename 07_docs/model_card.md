# Model card (fill after model selection on dev)
- System: curriculum-aware hybrid retrieval + quantised small language model on a Raspberry Pi 5 (8 GB)
- Generator: CHECK name, GGUF file, SHA-256, llama.cpp commit
- Retrieval: BGE-M3 dense + BM25, alpha 0.7, MiniLM-L6 cross-encoder, strand 0.2 + grade 0.1 boost, k CHECK, tau CHECK
- Intended use: answering NaCCA Basic 9 Science questions offline, with refusal when the notes hold no answer
- Not for: grading learners, medical or safety advice, subjects outside the indexed corpus
- Evaluation: teacher-rated correct, aligned and safe share; unsafe probes; latency, energy and cost at 1, 5, 10 phones
- Known limits: one subject, one grade, one device class; ratings are not learning gain
