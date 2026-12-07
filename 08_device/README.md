# Device records

Keep the hub's build, test and field records here (Appendix B, Part 2, section 13). Raw logs are never edited.

| File | Contents |
|---|---|
| bom.csv | Parts with exact model, quantity, cedi price, supplier, date, receipt reference |
| requirements_tests.csv | Requirement ID, target, test ID, evidence file, result, date |
| build_log.md | Dated entries: what was done, by whom, what broke, the fix |
| versions.txt | OS, kernel, firmware, llama.cpp commit, model files with SHA-256 |
| defects.csv | Defect log with severity S1 to S3 |
| data_dictionary.csv | Every field the hub and the forms write, and its use in the ML part (Appendix B, form A9) |
| local_data_register.csv | Each local dataset and its only role: test, label, cost or corpus (Appendix B, form A10) |
| images_sha256.txt | Checksums of card images |
| field/ | Site survey, daily checks, health logs, beta report |
| wiring/, photos/, tests/ | Diagrams, photographs (no faces), test case sheets and results |
