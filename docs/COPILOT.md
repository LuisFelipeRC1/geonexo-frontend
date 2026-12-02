# GeoNexo Copilot

## Input and privacy contract

The public functions `answer(snapshot, question, selected_id=None, api_key=None, model=None, client_factory=None)`, `local_answer(evidence, question='', selected_id=None)`, `local_evidence(snapshot)`, and `public_evidence(snapshot)` remain available.

`answer` first checks the existing Petrobras WAID allowlist. Authorized public records send only qualitative states, model-indicator semantics, scientific limitations, and at most 12 sanitized alert category/reason descriptors to Gemini. Exact counts, metrics, locations, region IDs, matrices, reconstruction arrays, and notes stay in Python. If the selected alert falls outside the first 12 candidates, its qualitative description replaces the last descriptor while Python retains the validated region ID locally. The user's raw question is normalized and mapped to a fixed intent prompt; it is never sent. Imported and other non-allowlisted files use local synthesis and do not call Gemini.

## Response contract

Existing consumers can continue to read:

- `answer`: deterministic findings and values, with an accepted Gemini interpretation and recommendation appended.
- `evidence_ids`: selected deterministically from the active snapshot.
- `focus_region`: selected by Python from the active alert context, otherwise `None`.
- `limitations`: scientific and response limitations.
- `origin`: `Gemini` or `Síntese local`.
- `fallback_reason`: present when local synthesis replaces Gemini.

The following optional, backward-compatible fields are also returned:

- `summary`: concise, locally grounded summary.
- `findings`: evidence-based observations or explicit unknowns.
- `recommended_actions`: list of action objects with required `text` and `evidence_ids`, and optional validated `region_id`.
- `evidence_values`: deterministic numeric values keyed by their evidence IDs. Do not replace these values with numbers generated in prose.
- `diagnostics`: optional safe response metadata, failure category, attempt count, and elapsed time. It never contains the API key, raw exception text, prompt, or model response.

Common IDs include `metric:measured`, `metric:missing`, `metric:accepted`, `metric:open`, `metric:coverage_gap_percent`, and `alert:<region_id>`. Reference metrics are keyed as `metric:reference_<method>_<mae|rmse|pixels>`. Optional v2 risk summaries use population-specific IDs such as `metric:risk_db_missing_positions_mean`, `metric:risk_db_retained_estimates_max`, and `metric:risk_db_open_estimates_count`.

The internal Gemini JSON is deliberately smaller than the public response: it contains only `interpretation` and `recommendation`. Python computes the public numeric narrative, comparison winner, evidence IDs and values, review action, and `focus_region`. Any model-supplied `evidence_ids` or `focus_region` fields are ignored. Alert codes in generated prose are accepted only when they match an active alert or its display alias; unknown codes are rejected.

## Insights and scientific safeguards

Question intents cover summaries, conclusions, method comparisons, review priority, alert explanations, open estimates, reliability, and limitations. Unrecognized natural-language questions are handled as bounded conclusions rather than rejected. Local answers distinguish observed counts from unknown causes, identify an operational review candidate when available, and explain when a true reference is missing. Method comparison uses MAE only when true reference metrics are present, explicitly handles ties, and formats MAE, RMSE, and comparable pixel counts from the snapshot.

Coverage describes estimates retained under the review policy; it is not precision. Natural missing data has no true reference for MAE/RMSE. Alerts are review candidates, not geological diagnoses. Model-specific uncertainty indicators are not probabilities of correct reconstruction. The `risk_db` field is described as expected absolute error in dB, not probability. Risk means/maxima use only finite risk values under the relevant mask: missing source positions (`~isfinite(original)`), retained estimates (`estimated_mask`), or open estimates (`abstained_mask`). If explicit estimate masks are unavailable, v2 `reconstruction_class` uses its documented classes (1/2 retained and 3 open); unavailable populations are omitted. Measured pixels are never included in these risk aggregates. Each population includes its finite-pixel count, the denominator used for its mean.

Method comparisons use reference metrics from the same active experiment. The bidirectional interpolation result is included only when its metric and the compared methods identify the same finite pixel count; mismatched denominators are not compared. Legacy v1 baseline/model metrics remain supported when they share the same experiment record. Ties are reported explicitly, including multi-method ties.

The optional model fields are read dynamically from the snapshot root, `model_outputs`, or a dictionary-valued `raw` field: `risk_db`, `reconstruction_class`, `high_risk_mask`, `acquisition_suspect_mask`, and `recommended_thresholds`. Interpolation metrics are read from `interpolation_metrics` or `experimental_metrics.interpolation`, and are added to comparisons only with compatible reference metrics. Arrays are summarized locally; complete masks and matrices are never included in the Gemini payload. Missing optional fields remain absent.

Gemini receives qualitative state only: whether measurements, missing positions, retained/open estimates, and reference metrics exist; bounded alert categories/reasons with numeric literals removed; and applicable scientific limitations. Exact counts, method scores, pixel locations, alert IDs, full masks, and arrays are reserved for deterministic Python output. Responses with digits, detected spelled-out numbers, or nonexistent region codes are rejected. This language check covers common Portuguese/English numeric forms but is not a general semantic proof.

## Gemini resilience

The OpenAI-compatible Gemini client has SDK retries disabled. The Copilot makes at most one explicit retry for HTTP 429/502/503/504, timeout, and connection failures. The current target budget is 14 seconds per operation and the per-request timeout is at most 6.5 seconds. A retry is skipped unless the delay and a minimum request window fit the remaining budget; `Retry-After` is honored for 429 only when it fits. These settings reduce expected latency but do not constitute a hard wall-clock guarantee because client and network scheduling can overrun configured timeouts. Authentication/configuration failures and invalid model output are not retried.

The optional `diagnostics` object identifies response validation failures (`empty_response`, `invalid_json`, `truncated_response`, `missing_required_fields`, `invalid_alert_id`, `numeric_claim`, and related categories), provider HTTP status, `finish_reason`, safe token usage, attempt count, and elapsed milliseconds. Raw response contents and exception messages are never logged or returned. Empty, invalid-JSON, truncated, or contract-invalid responses use the contextual local answer.

## Frontend integration

Existing UI code can continue to render `response["answer"]`, `response["origin"]`, `response.get("fallback_reason")`, and `response["focus_region"]` without changes. A future frontend may optionally render `summary`, enumerate `findings`, show `recommended_actions`, resolve numeric chips from `evidence_values`, and display sanitized `diagnostics`. It should treat `region_id` as a navigation target only after confirming that it is in the active analysis' candidates, and must not interpret coverage or uncertainty as accuracy or probability.

For local Docker validation, `.env.local` may hold `GEMINI_API_KEY` and `GEMINI_MODEL`; it is excluded by both `.gitignore` and `.dockerignore`. Pass it to the frontend with Docker's `--env-file` option rather than copying the file into the image or embedding the key in an image layer.

## Validation boundary

Automated tests use simulated Gemini clients and validate request privacy, retry limits, fallback behavior, evidence IDs, and compatibility. They do not prove that the external Gemini API is available or functioning.
