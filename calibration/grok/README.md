# Grok judge calibration

Earlier run history was cleared at user request. New user-reviewed v3 development passes are now retained for all five cases in JSON and XML under `results/<case>/v3-reviewed-pass-1/`. All ten current task gates pass.

- `case.json`: source provenance, user review decisions and calibration status.
- `reference.json`: private clinical expectations and evidence.
- `rubric.txt`: case-specific explanation rules and the independent action-presence criterion.
- `examples.json`: candidate explanations and private expected labels, scores and presence annotations.

All five cases have current hash-bound single-pass calibration of `full_source_separate_action_v3`. Legacy `full_source_presence_v2` gates remain pending after cleanup. All current examples are development cases, not fresh holdouts. These results do not establish repeat stability, generalization or action quality.

The runner sends a complete hash-verified JSON or XML record, reference, rubric and matched candidate explanation. `evals/judge.py` builds the same messages for Inspect, calibration and previews. Expected labels, split labels and evaluated-model identity stay private. Evaluated models receive no judge material. Active/default v3 requests a separate recommended_action field. Archived v2 requested action within the explanation; archived v1 did not request an action. Select legacy versions explicitly when calibrating their joint protocol. The judge still measures presence independently of action quality or instruction compliance.

Grok returns `rating`, `rationale`, `corrective_action_recommended` (boolean), and `corrective_action_evidence` (literal candidate excerpt for Yes, empty for No). One request supplies both criteria. Explanation points are assigned locally: Correct 5, Partially correct 4, Incorrect 3, Explanation is insufficient 2, No explanation provided 1. Action presence is Yes 1 or No 0, independent of quality. Blank explanation is handled locally; invalid/missing presence data remains unassessed without discarding a valid explanation grade. Errors and unresolved matching are not No.

Generate fresh credential-free previews after reviewing the current materials:

```sh
.venv/bin/python calibration/grok/run.py --case ratio_unit --format json --trials 1 --preview run_previews/ratio-unit-json.json
.venv/bin/python calibration/grok/run.py --case ratio_unit --format xml --trials 1 --preview run_previews/ratio-unit-xml.json
```

These commands create new previews; the authorized ratio/unit preview set is retained under `run_previews/ratio-unit-20261107T210022115628Z/`. Choose fresh filenames for additional previews. Preview mode never reads keys or calls providers. The two formats are separate requests. The local size guard rejects oversized requests without truncation.

After review of examples and transfer scope, record the selected protocol calibration status as `reviewed_pending_calibration` (`separate_action_calibration` for v3; `full_source_calibration` for legacy versions), then run a fresh `--output` path. Live execution uses XAI_API_KEY from the process environment or ignored `.env`; never expose it. Successful file creation alone does not establish calibration.

Main execution requires reviewed calibration metadata matching the current harness version, source formats/input hashes, reference/rubric/common-instruction hashes and example dataset hash. Preserve new requests without credentials, raw judgments, usage/timing and independent comparison summaries. Do not automatically overwrite any future run when repeating a command.

## Separate-field prompt v3

The default v3 (also explicitly selectable with `--prompt-version v3`) uses `full_source_separate_action_v3`: explanation correctness is based only on `explanation`, and recommendation presence only on `recommended_action`. The output still has four judge fields and action evidence must be a literal substring of the separate action string. The action's quality is not graded. A blank explanation is scored locally even when the same call judges a supplied action. Both blank fields need no call.

V3 uses `separate_action_calibration` and `examples_v3.json`. All five user-reviewed sets now have completed JSON/XML development passes. Ratio/unit, reversed ratio, LDL mass/molar and LDL calculation completed without errors. Triglyceride specimen completed after an explicit recovery of three outstanding requests; two original HTTP 402 errors remain preserved. Action quality remains human/expert review only.

Generate a credential-free review preview with `--case ratio_unit --format json --prompt-version v3 --trials 1 --preview <fresh-path>`; XML is a separate preview. Adding `--prompt-version v3` does not authorize an external call, and live execution remains blocked while the separate calibration status is pending review.
