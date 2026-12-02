# GeoNexo Copilot

## Input and privacy contract

The public functions `answer(snapshot, question, selected_id=None, api_key=None, model=None, client_factory=None)`, `local_answer(evidence, question='', selected_id=None)`, `local_evidence(snapshot)`, and `public_evidence(snapshot)` remain available.

`answer` first checks the existing Petrobras WAID allowlist. Authorized public records send qualitative states, deterministic scientific facts, model-indicator semantics, scientific limitations, at most 12 sanitized alert category/reason descriptors, and the user's question to the selected provider. The question is paired with a fixed intent guide and sanitized to remove numeric literals, email addresses, phone-like contacts, URLs, and common credential patterns; public well names and active alert labels are retained. The UI warns users not to include personal or confidential information because free-text sanitization cannot identify every sensitive detail. Exact counts, metrics, locations, region IDs, matrices, reconstruction arrays, and notes stay in Python. If the selected alert falls outside the first 12 candidates, its qualitative description replaces the last descriptor while Python retains the validated region ID locally. Imported and other non-allowlisted files use local synthesis and do not call either provider.

The Copilot composer submits with Enter; Shift+Enter inserts a newline. In allowlisted public analyses, each accepted question is sent with the qualitative analysis context to the configured provider. Provider errors or responses that fail validation continue to use the deterministic Python fallback.

## Response contract

Existing consumers can continue to read:

- `answer`: deterministic findings and values, with an accepted provider interpretation appended.
- `evidence_ids`: selected deterministically from the active snapshot.
- `focus_region`: selected by Python from the active alert context, otherwise `None`.
- `limitations`: scientific and response limitations.
- `origin`: `Groq`, `Gemini`, or `Síntese local`.
- `fallback_reason`: present when local synthesis replaces the selected provider.

The following optional, backward-compatible fields are also returned:

- `summary`: concise, locally grounded summary.
- `findings`: evidence-based observations or explicit unknowns.
- `recommended_actions`: Python-determined action objects with required `text` and `evidence_ids`, and optional validated `region_id`. Provider prose never replaces these actions.
- `evidence_values`: deterministic numeric values keyed by their evidence IDs. Do not replace these values with numbers generated in prose.
- `diagnostics`: optional safe response metadata, failure category, attempt count, and elapsed time. It never contains the API key, raw exception text, prompt, or model response.

Common IDs include `metric:measured`, `metric:missing`, `metric:accepted`, `metric:open`, `metric:coverage_gap_percent`, and `alert:<region_id>`. Reference metrics are keyed as `metric:reference_<method>_<mae|rmse|pixels>`. Optional v2 risk summaries use population-specific IDs such as `metric:risk_db_missing_positions_mean`, `metric:risk_db_retained_estimates_max`, and `metric:risk_db_open_estimates_count`.

The internal provider JSON is deliberately smaller than the public response: it contains only `interpretation` and `recommendation`. Python computes the public numeric narrative, comparison winner, evidence IDs and values, review action, and `focus_region`. Any model-supplied `evidence_ids` or `focus_region` fields are ignored, and the model's recommendation is not rendered or used to change Python's actions. Alert codes in generated prose are accepted only when they match an active alert or its display alias; unknown codes are rejected.

## Insights and scientific safeguards

Question intents cover summaries, conclusions, method comparisons, review priority, alert explanations, open estimates, reliability, and limitations. Unrecognized natural-language questions are handled as bounded conclusions rather than rejected. Local answers distinguish observed counts from unknown causes, identify an operational review candidate when available, and explain when a true reference is missing. Method comparison uses MAE only when true reference metrics are present, explicitly handles ties, and formats MAE, RMSE, and comparable pixel counts from the snapshot.

Coverage describes estimates retained under the review policy; it is not precision. Natural missing data has no true reference for MAE/RMSE. Alerts are review candidates, not geological diagnoses. Model-specific uncertainty indicators are not probabilities of correct reconstruction. The `risk_db` field is described as expected absolute error in dB, not probability. Risk means/maxima use only finite risk values under the relevant mask: missing source positions (`~isfinite(original)`), retained estimates (`estimated_mask`), or open estimates (`abstained_mask`). If explicit estimate masks are unavailable, v2 `reconstruction_class` uses its documented classes (1/2 retained and 3 open); unavailable populations are omitted. Measured pixels are never included in these risk aggregates. Each population includes its finite-pixel count, the denominator used for its mean.

Method comparisons use reference metrics from the same active experiment. The bidirectional interpolation result is included only when its metric and the compared methods identify the same finite pixel count; mismatched denominators are not compared. Legacy v1 baseline/model metrics remain supported when they share the same experiment record. Ties are reported explicitly, including multi-method ties.

The optional model fields are read dynamically from the snapshot root, `model_outputs`, or a dictionary-valued `raw` field: `risk_db`, `reconstruction_class`, `high_risk_mask`, `acquisition_suspect_mask`, and `recommended_thresholds`. Interpolation metrics are read from `interpolation_metrics` or `experimental_metrics.interpolation`, and are added to comparisons only with compatible reference metrics. Arrays are summarized locally; complete masks and matrices are never included in the provider payload. Missing optional fields remain absent.

The selected provider receives qualitative state only: whether measurements, missing positions, retained/open estimates, and reference metrics exist; deterministic method-comparison wording without metric values; the coverage-versus-precision boundary; the presence of a true reference; the Python-selected review category/reason; bounded alert categories/reasons with numeric literals removed; and applicable scientific limitations. Exact counts, method scores, pixel locations, alert IDs, full masks, and arrays are reserved for deterministic Python output. The response checks reject detected numbers, nonexistent region codes, known geological-cause terms, detected unsupported confidence claims, and category contradictions for the Python-selected alert. The deterministic facts and Python-owned actions remain authoritative; these checks do not prove general semantic validity.

## Provider configuration and resilience

The public `answer` signature is unchanged. Set `COPILOT_PROVIDER=groq` to select Groq, or `COPILOT_PROVIDER=gemini` to select Gemini. If the setting is absent, Gemini remains the default for compatibility with the deployed application. The selected provider is never replaced automatically by the other provider; missing credentials, invalid configuration, network errors, or invalid responses use local synthesis.

Groq uses `GROQ_API_KEY`, `GROQ_MODEL` (default `openai/gpt-oss-20b`), and `https://api.groq.com/openai/v1`. Requests use strict JSON Schema, `reasoning_effort=low`, a four-second request timeout, an eight-second operation budget, and at most one explicit retry. The OpenAI SDK's implicit retries are disabled. Gemini continues using `GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-3.1-flash-lite`), its existing JSON-object response mode, 6.5-second request timeout, and 14-second operation budget.

Both OpenAI-compatible clients have SDK retries disabled. The Copilot makes at most one explicit retry for HTTP 429/502/503/504, timeout, and connection failures. A retry is skipped unless the delay and a minimum request window fit the remaining budget; `Retry-After` is honored for 429 only when it fits. These settings reduce expected latency but do not constitute a hard wall-clock guarantee because client and network scheduling can overrun configured timeouts. Authentication/configuration failures and invalid model output are not retried.

The optional `diagnostics` object identifies response validation failures (`empty_response`, `invalid_json`, `truncated_response`, `missing_required_fields`, `invalid_alert_id`, `numeric_claim`, and related categories), provider HTTP status, `finish_reason`, safe token usage, attempt count, and elapsed milliseconds. Raw response contents and exception messages are never logged or returned. Empty, invalid-JSON, truncated, or contract-invalid responses use the contextual local answer.

## Frontend integration

Existing UI code can continue to render `response["answer"]`, `response["origin"]`, `response.get("fallback_reason")`, and `response["focus_region"]` without changes. A future frontend may optionally render `summary`, enumerate `findings`, show `recommended_actions`, resolve numeric chips from `evidence_values`, and display sanitized `diagnostics`. It should treat `region_id` as a navigation target only after confirming that it is in the active analysis' candidates, and must not interpret coverage or uncertainty as accuracy or probability.

For local Docker validation, `.env.local` may hold `COPILOT_PROVIDER`, `GROQ_API_KEY`, `GROQ_MODEL`, `GEMINI_API_KEY`, and `GEMINI_MODEL`; it is excluded by both `.gitignore` and `.dockerignore`. Pass it to the frontend with Docker's `--env-file` option rather than copying the file into the image or embedding a key in an image layer.

## Groq validation observation

The isolated experiment initially observed five accepted Groq responses with `openai/gpt-oss-20b`, a mean latency of 888 ms, and support for strict JSON Schema and low reasoning effort. That experiment also exposed overclaims about reliability, unsupported soil/geology speculation, and a mismatch between the text describing a local-deviation alert and the Python-selected `missing` region. The integration therefore preserves the deterministic actions, adds the selected category and comparison facts to the qualitative context, and rejects these observed contradictions. The initial result is a baseline, not evidence that the updated safeguards have passed a fresh live run.

After integration, the operator confirmed Free tier in the authenticated GroqCloud panel and one five-question round ran on public WAID `TATU-22 / tatu22_AMP00.csv` (CNN v1, interval 64 × 180, start 0, simulated 18% block gaps, seed 7, review threshold 0.2; 2,105 reference pixels). The API preflight found the model and accepted strict JSON Schema plus low reasoning effort. Results:

| Question | Origin | Latency | Tokens | Outcome |
| --- | --- | ---: | ---: | --- |
| Resumir o poço | Groq | 970 ms | 1,066 | Accepted; returned measured/missing/retained/open counts and qualitative method context. |
| Qual método foi melhor? | Groq | 815 ms | 1,011 | Accepted; OpenCV was correctly identified as lower-MAE for this reference experiment. |
| Posso confiar nessa reconstrução? | Groq | 924 ms | 1,048 | Accepted; explicitly distinguished complete coverage from precision and uncertainty from probability. |
| O que podemos concluir do intervalo? | Síntese local | 1,043 ms | 1,063 | The generated text triggered `unsupported_geological_claim`; rejected and replaced by local synthesis. |
| O que devo revisar primeiro? | Groq | 1,106 ms | 1,049 | Accepted; kept R01's Python-selected `missing` category. |

Four of five provider interpretations were accepted; mean end-to-end Copilot latency was 972 ms, with 5,237 response tokens reported. The availability preflight used another 149 tokens (5,386 total including preflight). No accepted response contradicted the deterministic method comparison or selected alert category; the unsupported geological statement was rejected rather than shown. There were no transport/API errors or retries. This is a single sample, not a guarantee of future latency or quality.

The latest recorded Gemini comparison before this integration accepted two of five answers, with a reported mean latency of 6,905 ms; the failures included two timeouts and one HTTP 503. `experiments/compare_groq_gemini.py --free-tier-confirmed` runs one five-question Groq round against the WAID TATU-22 scenario and prints per-answer latency, contract checks, deterministic evidence preservation, reported token usage, and errors. It refuses to call the provider unless that flag is supplied. The preflight API response itself cannot verify billing tier; Free was confirmed by the operator in the authenticated panel before this run. No billing settings were changed.

The GroqCloud Usage page requires an authenticated console session to verify the account tier. Model availability through the API does not establish whether the account is on the free tier. Do not change billing settings; record the tier only after checking the account's Billing/Usage panel.

## Validation boundary

The full Python suite passes **93 tests**. Automated tests use simulated provider clients and validate provider selection, request privacy, retry limits, fallback behavior, deterministic actions/evidence, and compatibility. They do not prove that either external API is available or verify the account's billing tier. The five-question run above was performed after integration with the operator-confirmed Free tier; it remains a single sample, not a guarantee of future latency or quality.

A browser smoke test on the active local `8505` container confirmed that “O que devo revisar primeiro?” reached Groq and returned an accepted interpretation (712 ms). “Qual método teve menor erro neste experimento?” also reached Groq, but its response was rejected as `numeric_claim` (918 ms); the Python synthesis then returned the deterministic method comparison and metrics. There was no transport/API error. This confirms the live provider path for a qualitative review question; numeric or otherwise invalid generated claims intentionally remain on the Python fallback, and this one-question sample does not establish that every phrasing will be accepted.
