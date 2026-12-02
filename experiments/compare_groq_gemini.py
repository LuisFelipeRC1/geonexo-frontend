"""Isolated, real-provider comparison for the public TATU-22 demo scenario."""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

GROQ_ENDPOINT = "https://api.groq.com/openai/v1"
GROQ_MODEL = "openai/gpt-oss-20b"
REQUIRED_ENV = ("GROQ_API_KEY",)
QUESTIONS = (
    "Resumir o poço.",
    "Qual método foi melhor?",
    "Posso confiar nessa reconstrução?",
    "O que podemos concluir do intervalo?",
    "O que devo revisar primeiro?",
)
INTERPRETATION_SCHEMA = {
    "type": "object",
    "properties": {
        "interpretation": {"type": "string"},
        "recommendation": {"type": "string"},
    },
    "required": ["interpretation", "recommendation"],
    "additionalProperties": False,
}
AVAILABILITY_SCHEMA = {
    "type": "object",
    "properties": {"ready": {"type": "boolean"}},
    "required": ["ready"],
    "additionalProperties": False,
}
PREVIOUS_GEMINI_RUN = {
    "date": "2026-12-02",
    "scenario": "TATU-22 / tatu22_AMP00.csv; v1; 64 × 180; 2,105 reference pixels",
    "accepted": 2,
    "total": 5,
    "results": [
        {"question": QUESTIONS[0], "origin": "Síntese local", "latency_ms": 16300, "error": "timeout"},
        {
            "question": QUESTIONS[1],
            "origin": "Gemini",
            "latency_ms": 8100,
            "error": None,
            "metrics": "OpenCV MAE/RMSE 0.4049/0.6793 dB; CNN v1 1.4344/1.6283 dB",
        },
        {"question": QUESTIONS[2], "origin": "Gemini", "latency_ms": 6900, "error": None},
        {"question": QUESTIONS[3], "origin": "Síntese local", "latency_ms": 16300, "error": "timeout"},
        {
            "question": QUESTIONS[4],
            "origin": "Síntese local",
            "latency_ms": 14200,
            "error": "HTTP 503",
        },
    ],
    "token_usage": None,
}


def _read_env_file() -> None:
    env_file = ROOT / ".env.local"
    if not env_file.is_file():
        return
    names = set(REQUIRED_ENV) | {"GROQ_MODEL"}
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        name, separator, value = line.partition("=")
        name = name.strip()
        if not separator or name not in names or os.environ.get(name):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        else:
            value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
        os.environ[name] = value


def _schema_response(schema_name: str, schema: dict) -> dict:
    return {
        "type": "json_schema",
        "json_schema": {
            "name": schema_name,
            "strict": True,
            "schema": schema,
        },
    }


def _safe_usage(usage) -> dict | None:
    if usage is None:
        return None
    result = {}
    for name in ("prompt_tokens", "completion_tokens", "total_tokens"):
        value = getattr(usage, name, None)
        if isinstance(value, int):
            result[name] = value
    details = getattr(usage, "completion_tokens_details", None)
    reasoning = getattr(details, "reasoning_tokens", None)
    if isinstance(reasoning, int):
        result["reasoning_tokens"] = reasoning
    return result or None


def _safe_error(exc: Exception) -> dict:
    status = getattr(exc, "status_code", None)
    return {
        "exception_type": type(exc).__name__,
        "status_code": status if isinstance(status, int) else None,
    }


def _check_groq_access(api_key: str) -> dict:
    from openai import OpenAI

    client = OpenAI(
        api_key=api_key,
        base_url=GROQ_ENDPOINT,
        timeout=10.0,
        max_retries=0,
    )
    started = time.perf_counter()
    result = {"endpoint": GROQ_ENDPOINT, "model": GROQ_MODEL, "listed": False}
    try:
        models = client.models.list()
        result["listed"] = any(item.id == GROQ_MODEL for item in models.data)
        result["list_elapsed_ms"] = round((time.perf_counter() - started) * 1000)
        if not result["listed"]:
            result["result"] = "model_not_listed_for_credentials"
            return result

        probe_started = time.perf_counter()
        probe = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": "Return ready=true as JSON."}],
            response_format=_schema_response("availability_probe", AVAILABILITY_SCHEMA),
            max_completion_tokens=128,
            extra_body={"reasoning_effort": "low", "include_reasoning": False},
            timeout=10.0,
        )
        content = probe.choices[0].message.content or ""
        try:
            parsed = json.loads(content)
        except (TypeError, json.JSONDecodeError):
            parsed = None
        result.update(
            {
                "inference_probe_passed": parsed == {"ready": True},
                "strict_json_schema": True,
                "reasoning_effort": "low",
                "probe_elapsed_ms": round((time.perf_counter() - probe_started) * 1000),
                "probe_finish_reason": probe.choices[0].finish_reason,
                "probe_usage": _safe_usage(probe.usage),
            }
        )
        result["result"] = (
            "available"
            if result["inference_probe_passed"]
            else "probe_response_invalid"
        )
        return result
    except Exception as exc:
        result.update(_safe_error(exc))
        result["result"] = "availability_check_failed"
        result["elapsed_ms"] = round((time.perf_counter() - started) * 1000)
        return result
    finally:
        client.close()


def _build_demo_snapshot() -> tuple[dict, dict]:
    import numpy as np
    from geonexo.service import evaluate_interval, review_lab_result
    from geonexo_frontend import (
        DEFAULT_MODEL_REPO_ID,
        DEFAULT_MODEL_REVISION,
        load_demo_catalog,
    )
    from runtime import cached_model
    from analysis_record import create_snapshot

    repo_override = os.environ.get("GEONEXO_MODEL_REPO_ID")
    revision_override = os.environ.get("GEONEXO_MODEL_REVISION")
    if repo_override and repo_override != DEFAULT_MODEL_REPO_ID:
        raise RuntimeError("Refusing non-default model repository; no model was loaded.")
    if revision_override and revision_override != DEFAULT_MODEL_REVISION:
        raise RuntimeError("Refusing non-default model revision; no model was loaded.")

    well = load_demo_catalog(ROOT / ".cache" / "waid", "tatu22")["tatu22"]
    model, metadata, sha, lock = cached_model(
        DEFAULT_MODEL_REPO_ID,
        DEFAULT_MODEL_REVISION,
        None,
    )
    version = str(metadata.get("artifact_version", "CNN v1"))
    if re.search(r"\bv2\b|unet", version, flags=re.IGNORECASE):
        raise RuntimeError("Refusing a v2 artifact; no analysis was run.")

    start, count, fraction, seed = 0, 64, 0.18, 7
    depth = well.depth[start : start + count]
    reference = well.values[start : start + count]
    with lock:
        lab = evaluate_interval(
            well, model, depth, reference, start, "blocks", fraction, seed
        )
    reviewed = review_lab_result(lab, 0.2)
    finite = reference[np.isfinite(reference)]
    raw = {
        "reconstruction": lab["model"],
        "uncertainty_score": lab["uncertainty_score"],
    }
    model_info = {"version": version, "sha": sha, "repo": DEFAULT_MODEL_REPO_ID}
    filename = "tatu22_AMP00.csv · primeiras 240 linhas"
    snapshot = create_snapshot(
        well,
        lab["masked"],
        depth,
        start,
        filename,
        raw,
        reviewed,
        model_info,
        {
            "mode": "Lacuna simulada",
            "mask": "blocks",
            "fraction": fraction,
            "seed": seed,
            "threshold": 0.2,
        },
        tuple(np.percentile(finite, [2, 98])),
    )
    snapshot["experimental_metrics"] = lab["metrics"]
    snapshot["reference"] = np.asarray(lab["reference"], dtype=float).copy()
    for candidate in snapshot["candidates"]:
        if candidate["category"] == "missing":
            candidate["message"] = (
                "Valor ocultado artificialmente para validação; "
                "o original verdadeiro foi guardado."
            )
    if not snapshot["source"].startswith("Petrobras"):
        raise RuntimeError("The sample is not identified as the public WAID source.")
    from copilot import public_evidence

    evidence = public_evidence(snapshot)
    if evidence is None or evidence.get("well") != "TATU-22":
        raise RuntimeError("TATU-22 did not pass the Copilot public-source allowlist.")
    return snapshot, evidence


def _json_safe(value):
    import numpy as np

    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, np.generic):
        return _json_safe(value.item())
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def _run_answer(provider: str, model: str, snapshot: dict, question: str, api_key: str) -> dict:
    from copilot import answer, local_answer, local_evidence

    baseline = local_answer(local_evidence(snapshot), question)
    started = time.perf_counter()
    previous_provider = os.environ.get("COPILOT_PROVIDER")
    os.environ["COPILOT_PROVIDER"] = provider.casefold()
    try:
        response = answer(
            snapshot,
            question,
            api_key=api_key,
            model=model,
        )
    finally:
        if previous_provider is None:
            os.environ.pop("COPILOT_PROVIDER", None)
        else:
            os.environ["COPILOT_PROVIDER"] = previous_provider
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    accepted = response.get("origin") == provider
    expected_origin = provider if accepted else "Síntese local"
    actions = response.get("recommended_actions", [])
    active_ids = {
        item.get("region_id")
        for item in snapshot.get("candidates", [])
        if isinstance(item.get("region_id"), str)
    }
    action_regions_valid = all(
        item.get("region_id") is None or item.get("region_id") in active_ids
        for item in actions
    )
    findings = response.get("findings", [])
    return {
        "question": question,
        "provider": provider,
        "model": model,
        "origin": expected_origin,
        "copilot_contract_origin": response.get("origin"),
        "accepted": accepted,
        "latency_ms": elapsed_ms,
        "answer": response.get("answer"),
        "summary": response.get("summary"),
        "findings": findings,
        "recommended_actions": actions,
        "evidence_ids": response.get("evidence_ids"),
        "evidence_values": response.get("evidence_values"),
        "focus_region": response.get("focus_region"),
        "fallback_reason": (
            response["fallback_reason"]
            if not accepted and isinstance(response.get("fallback_reason"), str)
            else None
        ),
        "diagnostics": response.get("diagnostics"),
        "quality_checks": {
            "qualitative_interpretation_accepted": accepted
            and any(
                isinstance(item, str)
                and item.startswith("Interpretação qualitativa:")
                for item in findings
            ),
            "deterministic_evidence_ids_preserved": (
                response.get("evidence_ids") == baseline.get("evidence_ids")
            ),
            "deterministic_values_preserved": (
                response.get("evidence_values") == baseline.get("evidence_values")
            ),
            "deterministic_focus_region_preserved": (
                response.get("focus_region") == baseline.get("focus_region")
            ),
            "recommended_regions_valid": action_regions_valid,
        },
    }


def _provider_summary(results: list[dict]) -> dict:
    accepted = [item for item in results if item["accepted"]]
    latencies = [item["latency_ms"] for item in results]
    usage = [(item.get("diagnostics") or {}).get("usage") for item in results]
    usage = [item for item in usage if isinstance(item, dict)]
    total_tokens = sum(item.get("total_tokens", 0) for item in usage)
    return {
        "accepted": len(accepted),
        "total": len(results),
        "acceptance_rate": len(accepted) / len(results) if results else None,
        "mean_latency_ms": round(sum(latencies) / len(latencies)) if latencies else None,
        "total_tokens_reported": total_tokens if usage else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the isolated Groq TATU-22 Copilot comparison.")
    parser.add_argument(
        "--free-tier-confirmed",
        action="store_true",
        help="Confirm that the authenticated GroqCloud Billing/Usage panel shows the Free tier.",
    )
    args = parser.parse_args()
    _read_env_file()
    logging.getLogger("copilot").disabled = True
    if not args.free_tier_confirmed:
        print(
            json.dumps(
                {
                    "result": "free_tier_confirmation_required",
                    "tests_run": False,
                    "note": "Verify the GroqCloud Billing/Usage panel first; model availability does not verify the account tier.",
                },
                ensure_ascii=False,
            )
        )
        return 2
    missing = [name for name in REQUIRED_ENV if not os.environ.get(name)]
    if missing:
        print(json.dumps({"result": "missing_configuration", "missing_names": missing}))
        return 2

    configured_model = os.environ.get("GROQ_MODEL") or GROQ_MODEL
    if configured_model != GROQ_MODEL:
        print(
            json.dumps(
                {
                    "result": "model_configuration_mismatch",
                    "required_model": GROQ_MODEL,
                    "configured_model": configured_model,
                    "tests_run": False,
                },
                ensure_ascii=False,
            )
        )
        return 2

    availability = _check_groq_access(os.environ["GROQ_API_KEY"])
    print(
        json.dumps(
            {
                "stage": "groq_availability_preflight",
                "account_plan_verified": False,
                "operator_confirmed_free_tier": args.free_tier_confirmed,
                "note": "The API does not expose a definitive billing-plan indicator; no billing settings were changed.",
                **availability,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    if availability.get("result") != "available":
        print(json.dumps({"result": "tests_not_run", "reason": "Groq preflight did not pass"}))
        return 2

    try:
        snapshot, evidence = _build_demo_snapshot()
    except Exception as exc:
        print(
            json.dumps(
                {
                    "result": "scenario_setup_failed",
                    "exception_type": type(exc).__name__,
                    "tests_run": False,
                },
                ensure_ascii=False,
            )
        )
        return 2

    results = []
    for question in QUESTIONS:
        results.append(
            _run_answer(
                "Groq",
                GROQ_MODEL,
                snapshot,
                question,
                os.environ["GROQ_API_KEY"],
            )
        )
    grouped = {"Groq": results}
    report = {
        "scenario": {
            "well": "TATU-22",
            "source_file": "tatu22_AMP00.csv",
            "mode": "Lacuna simulada",
            "interval": "64 × 180, start 0",
            "mask": "Blocos",
            "requested_fraction": 0.18,
            "seed": 7,
            "review_threshold": 0.2,
            "model_version": snapshot.get("model", {}).get("version"),
            "integrity": evidence.get("integrity"),
            "reference_metrics": evidence.get("reference_error_metrics"),
        },
        "request_options": {
            "groq": {
                "endpoint": GROQ_ENDPOINT,
                "model": GROQ_MODEL,
                "strict_json_schema": True,
                "reasoning_effort": "low",
                "include_reasoning": False,
            },
        },
        "operator_confirmed_free_tier": args.free_tier_confirmed,
        "previous_gemini_validation": PREVIOUS_GEMINI_RUN,
        "summary": {provider: _provider_summary(items) for provider, items in grouped.items()},
        "results": results,
    }
    print(json.dumps(_json_safe(report), ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
