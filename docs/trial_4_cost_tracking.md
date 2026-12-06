# Trial 4 cost tracking

Starting balances supplied by the user on November 8, 2026. Amounts are in USD and have not been independently verified against provider accounts.

Trial 4 completed after renewed user authorization: 30 unique task/model outcomes, 30 successful samples and no sample errors. Ending balances were supplied by the user after completion. No account adjustments or unrelated usage were reported; these have not been independently ruled out. Record any top-ups, unrelated usage, refunds or other balance adjustments before attributing balance changes to this trial.

Run ID: `study-v3-trial-4-cost`. Uses prompt v3, all ten tasks and the same three evaluated models with Grok judging. Prior-outcome linkage: `views/study-v3-trial-3-completed`. The 85-test offline preflight suite passed. Operational controls follow Trial 3 recovery: 180-second model attempt timeout, 60-second judge attempt timeout and 300-second sample limit. No automatic retry is requested. Logs and reports remain separate from Trials 1–3.

Verified current input, prompt, reference and rubric bindings, Trial 4 numbering, resolved judge states and the minimum five-minute prior-trial intervals for all 30 pairs. First model start: 2026-11-08 11:36:30 EST; final model completion: 12:13:28 EST. The model-call span was approximately 37 minutes; this is not an independently reconciled billing duration. Explanation outcomes: 12 Correct, 1 Partially correct and 17 local No explanation provided outcomes. Action quality remains human/expert review only.

Results: `reports/clinical-consistency/study-v3-trial-4-cost/`. Prepared review view: `views/study-v3-trial-4-cost/`. Original three-trial consolidated results and workbook were not replaced.

| Provider | Model / role | Starting balance (USD) | Ending balance (USD) | Trial cost (USD) |
|---|---|---:|---:|---:|
| Google | Argon — evaluated model | 25.00 | 24.71 | 0.29 |
| OpenAI | Astra — evaluated model | 25.00 | 17.53 | 7.47 |
| Anthropic | Fable — evaluated model | 25.00 | 11.13 | 13.87 |
| xAI | Grok — judge | 55.00 | 53.57 | 1.43 |
| **Total** | | **130.00** | **106.94** | **23.06** |

Total observed balance decrease: **$23.06**, comprising **$21.63** for evaluated-model providers and **$1.43** for the judge provider. Across 30 task/model outcomes, the aggregate cost including judging averages approximately **$0.77 per outcome**. This is a balance-derived estimate, conditional on no unrelated usage or account adjustments.

Without account adjustments or unrelated usage, cost equals starting balance minus ending balance. Otherwise reconcile those adjustments separately. Balance-derived costs may be affected by billing delays and displayed balance precision.

Trial 4 is an additional trial and must remain distinct from the completed three-trial, 90-outcome study and its consolidated export.
