# GeoNexo Copilot

## Input and privacy contract

The public functions `answer(snapshot, question, selected_id=None, api_key=None, model=None, client_factory=None)`, `local_answer(evidence, question='', selected_id=None)`, `local_evidence(snapshot)`, and `public_evidence(snapshot)` remain available.

`answer` first checks the existing Petrobras WAID allowlist. Authorized public records may send bounded integrity metrics, model metadata, scalar summaries of optional model outputs, reference metrics, and at most 12 alert descriptors to Gemini. If the selected alert falls outside the first 12 candidates, it replaces the last descriptor so the request remains capped at 12 and still includes the selected region. It never sends image matrices, reconstruction arrays, notes, or the user's raw question. Questions are normalized and mapped to a fixed intent prompt. Imported and other non-allowlisted files use local synthesis and do not call Gemini.

## Response contract

Existing consumers can continue to read:

- `answer`: concise narrative.
- `evidence_ids`: validated IDs from the active snapshot.
- `focus_region`: a region ID present in the current evidence, otherwise `None`.
- `limitations`: scientific and response limitations.
- `origin`: `Gemini` or `Síntese local`.
- `fallback_reason`: present when local synthesis replaces Gemini.

The following optional, backward-compatible fields are also returned:

- `summary`: concise, locally grounded summary.
- `findings`: evidence-based observations or explicit unknowns.
- `recommended_actions`: list of action objects with required `text` and `evidence_ids`, and optional validated `region_id`.
- `evidence_values`: deterministic numeric values keyed by their evidence IDs. Do not replace these values with numbers generated in prose.

Common IDs include `metric:measured`, `metric:missing`, `metric:accepted`, `metric:open`, `metric:coverage_gap_percent`, and `alert:<region_id>`. Reference metrics are keyed as `metric:reference_<method>_<mae|rmse|pixels>`. Optional v2 risk summaries use population-specific IDs such as `metric:risk_db_missing_positions_mean`, `metric:risk_db_retained_estimates_max`, and `metric:risk_db_open_estimates_count`.

## Insights and scientific safeguards

Question intents cover summaries, conclusions, method comparisons, review priority, alert explanations, open estimates, reliability, and limitations. Unrecognized natural-language questions are handled as bounded conclusions rather than rejected. Local answers distinguish observed counts from unknown causes, identify an operational review candidate when available, and explain when a true reference is missing. Method comparison uses MAE only when true reference metrics are present and explicitly handles ties.

Coverage describes estimates retained under the review policy; it is not precision. Natural missing data has no true reference for MAE/RMSE. Alerts are review candidates, not geological diagnoses. Model-specific uncertainty indicators are not probabilities of correct reconstruction. The `risk_db` field is described as expected absolute error in dB, not probability. Risk means/maxima use only finite risk values under the relevant mask: missing source positions (`~isfinite(original)`), retained estimates (`estimated_mask`), or open estimates (`abstained_mask`). If explicit estimate masks are unavailable, v2 `reconstruction_class` uses its documented classes (1/2 retained and 3 open); unavailable populations are omitted. Measured pixels are never included in these risk aggregates. Each population includes its finite-pixel count, the denominator used for its mean.

Method comparisons use reference metrics from the same active experiment. The bidirectional interpolation result is included only when its metric and the compared methods identify the same finite pixel count; mismatched denominators are not compared. Legacy v1 baseline/model metrics remain supported when they share the same experiment record. Ties are reported explicitly, including multi-method ties.

The optional model fields are read dynamically from the snapshot root, `model_outputs`, or a dictionary-valued `raw` field: `risk_db`, `reconstruction_class`, `high_risk_mask`, `acquisition_suspect_mask`, and `recommended_thresholds`. Interpolation metrics are read from `interpolation_metrics` or `experimental_metrics.interpolation`, and are added to comparisons only with compatible reference metrics. Arrays are summarized locally; complete masks and matrices are never included in the Gemini payload. Missing optional fields remain absent.

## Gemini resilience

The OpenAI-compatible Gemini client has SDK retries disabled. The Copilot performs at most one explicit retry for HTTP 429/502/503/504, timeout, and connection failures, with an 18-second operation budget and per-request timeout. For 429, `Retry-After` is honored only if a retry can fit the remaining budget. Authentication/configuration failures are not retried. Empty, invalid-JSON, or contract-invalid responses use the contextual local answer. Error text is reduced to a safe status or generic diagnostic; raw exceptions and credentials are not exposed.

## Frontend integration

Existing UI code can continue to render `response["answer"]`, `response["origin"]`, `response.get("fallback_reason")`, and `response["focus_region"]` without changes. A future frontend may optionally render `summary`, enumerate `findings`, show `recommended_actions`, and resolve numeric chips from `evidence_values` using each action/finding's evidence IDs. It should treat `region_id` as a navigation target only after confirming that it is in the active analysis' candidates, and must not interpret coverage or uncertainty as accuracy or probability.

## Validation boundary

Automated tests use simulated Gemini clients and validate request privacy, retry limits, fallback behavior, evidence IDs, and compatibility. They do not prove that the external Gemini API is available or functioning.
