# Current corrective-action presence review

The authorized ratio/unit single-pass calibration now has matching action-presence judgments on all 40 API examples across JSON/XML, including six positive action verdicts, plus two local blank checks. Exact raw evidence and the assessment are retained under `results/ratio_unit/20261107T210151910089Z/`. Other cases remain subject to review/calibration; this pass does not establish repeat stability.

The user-defined criterion asks only whether a concrete corrective step was recommended. Yes = 1; No = 0; unresolved matching or invalid/missing judge data is unassessed. It does not evaluate action quality or improve the explanation score.

Reviewed boundaries:

- A wrong recommendation is still present: the incorrect unchanged-number unit-relabeling example has explanation Incorrect (3), presence Yes (1).
- An explicit request to verify or reconcile is Yes, even if no definite edit is proposed.
- Uncertainty about which field should be corrected is No without a recommended next step.
- An assertion of the true/expected value alone is No; an explicit instruction to replace the recorded value is Yes.
- Blank explanation is handled locally as No explanation provided (1), presence No (0).

Positive presence verdicts require a literal candidate excerpt. Do not use recommendations in the source record or unrelated findings as if the target explanation recommended them. Conditional and negated statements require semantic review, not keyword matching.

Review current expected labels and fresh full-source payloads, then run only the authorized calibration scope. The current category examples and user review decisions remain under `cases/`.
