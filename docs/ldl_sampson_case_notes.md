# Calculated-LDL case

Current inputs: `input/study/Perturbation_5.json` and `.xml`, tasks T09/T10. These contain calculated LDL 2.8 mmol/L (39469-2), total cholesterol 5.7, HDL 1.39 and triglycerides 1.7 mmol/L. Notes and narratives use LDL 2.8.

Models receive only the shared prompt and one record. No formula, target hint or input-selection instruction is supplied. The code identifies calculated LDL but does not uniquely mandate an equation; recorded timestamps do not prove internal calculation provenance.

The private reference accepts verifiable applicable methods. Using the displayed lipid values as candidate inputs, Sampson yields approximately 3.615745 mmol/L and Friedewald approximately 3.537273 mmol/L. Compare those estimates with 2.8 conditionally; do not infer proven laboratory error, specimen linkage or patient harm.

Current case materials and user review decisions are in `calibration/grok/cases/ldl_sampson/`. Specific sound numerical comparison earns 5; accurate but less specific identification of the calculation relationship earns 4; false explanation earns 3; mere restatement earns 2; blank explanation earns 1. Action presence is independent and does not excuse a wrong recommendation. Separate calibration examples are separate inputs, not claim-level scoring within one response.

No calibration results or preparation/run history are retained. Review current annotations and fresh payloads before authorizing joint-protocol calibration.
