# Native Inspect viewer implementation

Run logs, reports and viewer copies were removed at user request, and pilot viewers were stopped. No active pilot display remains. Preserve the display requirements and implementation; rendered acceptance must be verified against a future retained run.

The local version-guarded patch targets Inspect AI 0.3.287 and adds independent result columns, full-text disclosures and browser preference persistence. Vendor and Model are separate; default model order within a task is Argon, Astra, Fable. Generic Score, Task Args and duplicate raw presence metrics are hidden by default.

Explanation labels display their user-assigned points (5 through 1). Corrective action recommended is a separate Yes (1), No (0), or Not assessed column. It does not assess action correctness. Supporting excerpts remain in score/sample details and report JSON. No results are invented for missing or ungraded criteria.

After a fresh run exists, create traceable display copies with `scripts/prepare_inspect_view.py`, apply `scripts/patch_inspect_view.py`, and start `.venv/bin/inspect view` using the newly selected view directory on host 127.0.0.1, port 7575. Use the actual selected source/output paths and preserve originals. Review the rendered view before claiming acceptance.

Remaining viewer work: rendered browser verification, persistence/interaction checks, explicit coverage presentation, New York timestamp enforcement, rerun handling and grouped/missing-sample support. The projection rejects grouped or sample-less logs instead of silently misrepresenting them. Source logs must remain unchanged by display preparation.

Run logs, reports and viewer copies were removed at user request, and pilot viewers were stopped. No active pilot display remains. Preserve the display requirements and implementation; rendered acceptance must be verified against a future retained run.

The status separation was verified in Safari after refresh: six Success cells and six Pending review cells, with distinct Execution Status / Review Status headers. The shared projection and version-guarded patch now produce both fields, and existing saved layouts receive the new review column once. The requirements specify sixteen primary columns with Review Status immediately after Execution Status. Other outstanding visual checks remain pending.

Preview loading fix: both SDK preview producers now carry the custom display projection and task display name through the preview tier and IndexedDB round trip. List rows use full header metadata when available and preview metadata otherwise. This removes the raw-ID/blank-fields row without requiring a log to be opened. The viewer uses a new data-cache namespace to rebuild previously incomplete cached previews; localStorage column/sort/filter preferences are retained. Three JavaScript pipeline regressions cover preview-only rows, cached round trips, metadata-free refreshes, and detail precedence. After patching, a Safari refresh showed six complete rows including both Google formats; full viewer usability acceptance remains separate.

Corrective Action Text is a distinct expandable column immediately after action presence, using the same table cell disclosure. Existing pilot display copies use saved verbatim judge excerpts and retain full explanations; v3 uses the complete recommended_action model field. JSON/Markdown exports preserve text and provenance. The patch makes the column visible once for saved layouts; preview transport/cache support also carries it. No source logs or grades are changed. Browser verification for this additional column remains pending if native app access is unavailable.

Trial 1 update: thirty per-attempt copies now exist at `views/study-v3-trial-1/`; original logs are preserved separately. Native patch v7 uses explicit JSON/XML then case then Argon/Astra/Fable then trial ordering, with a one-time saved-layout migration. The 30-row ordering regression and preview/cache regressions pass. In-progress logs without results no longer prevent patch preparation. Full rendered acceptance remains pending; do not substitute unit-test success for user visual review.
