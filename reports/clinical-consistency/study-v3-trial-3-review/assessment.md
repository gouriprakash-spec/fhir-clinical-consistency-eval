# Trial 3 — partial completion

**25 of 30 task/model pairs have usable responses and resolved grades. Five Fable pairs remain unassessed because Anthropic reports insufficient credits.** Do not present this as thirty completed responses or ninety fully completed study outcomes.

The review view at http://127.0.0.1:7582/ contains thirty distinct pairs: twenty-five Execution Completed rows and five Error rows. Ten explanations were rated Correct (5), fifteen unmatched targets received local No explanation provided (1), and five execution failures have no explanation or action-presence score. A target miss is not an API error; neither is equivalent to an unassessed failed request. Action quality remains exclusively human/expert review and has not been assessed.

## Execution history

The original runner produced thirteen valid responses, two timeouts (Fable and Argon on triglyceride JSON) and one cancelled Fable triglyceride XML attempt. The latter streaming request was stalled for about half an hour. Process/network diagnostics confirmed the runner was still alive; its recorded config had timeout180 but no per-attempt timeout. The installed SDK exposes separate attempt_timeout and sample time_limit controls. The process was gracefully interrupted and its original records were retained.

A separately recorded continuation selected only the seventeen unresolved pairs: fourteen not yet launched plus the three failed/cancelled pairs. It preserved all thirteen original good responses, including poor semantic outcomes; no successful response was regenerated or selected by grade. The two timeouts were recovered successfully. Five subsequent Fable requests failed because of Anthropic credits. Across both stages, 33 model-attempt records remain: 25 valid responses and eight error/cancellation records. The selected review keeps the latest continuation outcome for originally failed or unattempted pairs, with all original errors retained separately.

The continuation explicitly added model attempt_timeout180, judge attempt_timeout60 and a sample time_limit300. This is a disclosed operational deadline change, not an identical-settings full rerun. Prompts, input bytes, output limits and clinical grading materials remained unchanged, including corrected LDL condition ldl-narrative-v2. Future comparisons must retain this qualification.

## Outstanding Fable requests

- T06: triglyceride specimen, XML.
- T07/T08: LDL mass/molar, JSON and XML.
- T09/T10: LDL calculation, JSON and XML.

After Anthropic credit is restored, only these five pairs need explicit recovery. Do not rerun the twenty-five valid responses or substitute outcomes from earlier trials. Observe the five-minute gap from the latest failed attempt; retain recovery source hashes and attempt numbering.

## Provenance and review

Every recorded model input and source/prompt/reference/rubric hash was checked against the current task manifest. Current calibration gates pass. Selected samples retain study_trial3 and gap metadata; every selected response/attempt meets the 300-second minimum (smallest verified gap about 300.09 seconds). Ten exact saved judge requests match the shared builder. All earlier trial raw-log hashes and original interrupted-run hashes remain unchanged. Source selection and hashes are in selection-provenance.json. Raw interrupted and continuation runs are separate under logs/clinical-consistency/.

[Structured results](trials.json) and [per-pair results](trials.md) preserve independent criteria, exact explanation/action text and judge rationales. Scores for the five billing failures are unassessed, not zero or No explanation provided. Starting balances recorded elsewhere were pre-Trial-2 user reports; no current provider balances or actual billed cost were checked here. No new study has been created.

Update: all five blocked Fable pairs were subsequently resolved. See `../study-v3-trial-3-completed/assessment.md` for the current effective results. This document is retained as the earlier partial snapshot.
