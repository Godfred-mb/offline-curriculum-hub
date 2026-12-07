# Falsification log (frozen before any rating; dated entries only, never edited afterwards)

## Frozen plan (fill the date and commit before Stream B rating)
- Date frozen: CHECK
- Margin: 0.10 rated share (anchor: teacher decision anchor, form 08; noise floor CHECK)
- Primary test: exact McNemar per comparison. Family (Holm): L1, L2b, L3, L4, L6 (120 items) and L2 (60 items)
- Equivalence (TOST, 90%): L2b, L4, L6; L5c on MCQ
- Prompt variant 1 is primary. Rated outputs: greedy, run 0.
- Positive control: planted 10-point gain must be detected; degraded copy must score lower on MCQ.
- Outcome table:
  - Gain: hub beats every alternative at measured cost.
  - Equivalence: generation adds no rated quality over the best simple rule; claim moves to coverage, refusals, time and cost.
  - Inconclusive: report the bound honestly, never "no difference".
  - Worse: a simple rung beats the small model on the hub.

## Entries (date, what was tried, what happened)
- 2026-11-25: starter demo run on synthetic data. Planted 10-point gain at n = 120, 15% discordance: detected in about 79% of
  simulations (raw alpha) and about 53% at alpha/6. Raise the open test items or narrow the family before rating (supervisor).
