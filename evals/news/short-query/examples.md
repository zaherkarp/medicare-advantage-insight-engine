# Independent examples and legacy diagnostics — NOT owner labels

Do not show this sheet before the owner writes the authentic queries.
These strings and illustrative intents were written for this design without
inspecting retrieved candidates for them. They were created after the
previous research was known, so they are not a blind or temporal holdout.
No answerability, story IDs, grades, or owner acceptance are claimed.
If used, lock intent before retrieval, pool blindly, and obtain separately
documented judgments. Keep all example metrics separate from owner-written
metrics.

| Example ID | Short input | Illustrative intent (not an expected answer) | Probe |
|---|---|---|---|
| sq-ex-001 | HCC | News about hierarchical condition categories | Acronym-only |
| sq-ex-002 | CMMI | News about the CMS Innovation Center | Acronym-only |
| sq-ex-003 | D-SNP | Dual-eligible special needs plan developments | Punctuation/token boundary |
| sq-ex-004 | HOS | Developments involving the Health Outcomes Survey | Acronym ambiguity |
| sq-ex-005 | Wellcare | News about that insurance brand, not generic well-being | Payer/brand |
| sq-ex-006 | Molina | News involving the insurer | Entity-only |
| sq-ex-007 | network adequacy | Plan network adequacy issues | Two-term topical |
| sq-ex-008 | prior authorization | Policy or operations developments on prior authorization | Broad multi-hit |
| sq-ex-009 | Medicaid redetermination | Developments on Medicaid eligibility redetermination | Context and prefix matching |
| sq-ex-010 | diabetes | Diabetes-related developments in this news archive | Broad single term |
| sq-ex-011 | robotics | News about robotics, if present in this snapshot | Possible low-coverage control (not pre-labelled unanswerable) |
| sq-ex-012 | hcc | Same intended topic as sq-ex-001 | Case variant; same intent group, not independent sample |

Provenance for all rows above: independent_example; vetting: pending.
Owner acceptance or editing changes the row to owner_accepted_example, not
owner_written. These are hypotheses, not statements about glossary
membership or what's in the snapshot.

## Known failure probes (legacy_diagnostic, never new adoption evidence)

These explicitly come from #112 and the earlier failure analysis. Useful
for checking the mechanism/pinned table, but contaminated as measures of
generalization. The shortened intents are illustrative; original grades
cannot be reused automatically.

| Probe ID | Input | Reason to examine |
|---|---|---|
| sq-diag-001 | QBP | Prior failure 007; absent from public expansion table |
| sq-diag-002 | BCBSMA | Prior failure 010; absent from public table |
| sq-diag-003 | IBX | Prior failure 011; absent from public table |
| sq-diag-004 | RPM | Known unrelated glossary expansion; check noise |
| sq-diag-005 | CMS | Expansion can activate; common acronym may bring broad noise |
| sq-diag-006 | Anthem | Payer alias activation |
| sq-diag-007 | Aetna | Payer alias expansion can bring unrelated parent-company news |

No grades or confirmed owner labels are attached to any diagnostic.
