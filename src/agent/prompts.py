"""Pure prompt-building and response-parsing functions — no network calls,
so they're testable without an API key. See
docs/system_specification.md section 8."""

import json
import re
from dataclasses import dataclass

from src.explainability.shap_explainer import FeatureContribution

VALID_SEVERITIES = {"low", "medium", "high", "critical"}


@dataclass(frozen=True)
class AlertContext:
    alert_id: int
    predicted_label: str
    confidence: float
    is_anomaly: bool
    top_features: list[FeatureContribution]
    similar_alert_count: int
    lookback_minutes: int


def build_system_prompt() -> str:
    return (
        "You are a SOC (Security Operations Center) triage assistant for "
        "SentinelAI, an intrusion-detection platform for CIC-IDS2017-style "
        "network flow data. You are given one flagged network flow, the "
        "intrusion-detection model's prediction and confidence, an "
        "independent anomaly-detector flag, the flow features that most "
        "influenced the model's decision (via SHAP), and how many similar "
        "alerts have fired recently. Write a concise, analyst-ready "
        "incident report. Respond with ONLY a single JSON object — no "
        "markdown fences, no prose before or after it — with exactly these "
        "keys: \"severity\" (one of: low, medium, high, critical), "
        "\"summary\" (2-4 sentences explaining what this flow looks like "
        "and why), and \"recommended_action\" (1-2 sentences of concrete "
        "next steps for an analyst)."
    )


def build_user_prompt(context: AlertContext) -> str:
    features_lines = "\n".join(
        f"  - {f.feature}: value={f.value:.4g}, SHAP contribution={f.shap_value:+.4f}"
        for f in context.top_features
    )

    anomaly_line = (
        "This flow ALSO tripped the independent zero-day anomaly detector "
        "(its traffic pattern looks statistically unlike the BENIGN "
        "baseline, regardless of the label above)."
        if context.is_anomaly
        else "The anomaly detector did not flag this flow as statistically unusual."
    )

    return (
        f"Alert #{context.alert_id}\n"
        f"Predicted label: {context.predicted_label}\n"
        f"Model confidence: {context.confidence:.1%}\n"
        f"{anomaly_line}\n"
        f"Top contributing features (SHAP, this prediction):\n{features_lines}\n"
        f"Similar alerts (same label) in the last {context.lookback_minutes} "
        f"minutes: {context.similar_alert_count}\n\n"
        "Respond with the JSON object described in the system prompt."
    )


def parse_response(raw_text: str) -> dict:
    """Extracts and validates the {severity, summary, recommended_action}
    JSON object. Tolerates the model wrapping it in prose/markdown fences;
    raises ValueError on anything that still can't be made sense of, so the
    caller can retry or surface a clear error."""
    candidate = raw_text.strip()
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", candidate, re.DOTALL)
        if match is None:
            raise ValueError(f"no JSON object found in agent response: {raw_text!r}")
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise ValueError(f"agent response is not valid JSON: {raw_text!r}") from exc

    missing = {"severity", "summary", "recommended_action"} - parsed.keys()
    if missing:
        raise ValueError(f"agent response missing keys {sorted(missing)}: {parsed!r}")

    severity = str(parsed["severity"]).strip().lower()
    if severity not in VALID_SEVERITIES:
        raise ValueError(f"agent response has invalid severity {severity!r}: {parsed!r}")

    return {
        "severity": severity,
        "summary": str(parsed["summary"]).strip(),
        "recommended_action": str(parsed["recommended_action"]).strip(),
    }
