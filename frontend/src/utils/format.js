export const CATEGORY_LABELS = {
  language_accessibility: "Language Accessibility",
  readability: "Readability",
  instruction_clarity: "Instruction Clarity",
  visual_document_accessibility: "Visual / Document Accessibility",
  digital_accessibility: "Digital Accessibility",
  information_completeness: "Information Completeness",
};

export const PROVIDER_LABELS = {
  deterministic: "Deterministic checks (offline)",
  groq: "Groq",
  legacy_llm: "Legacy OpenAI-compatible provider",
  unknown: "Unknown provider",
};

export const FALLBACK_REASON_LABELS = {
  missing_credentials: "No API key was configured for the requested provider.",
  authentication_failed: "The provider rejected the configured credentials.",
  rate_limited: "The provider rate limit was reached.",
  timeout: "The provider request timed out.",
  network_error: "The provider could not be reached over the network.",
  model_unavailable: "The configured model is not available.",
  malformed_response: "The provider returned a response that could not be parsed.",
  schema_validation_failed: "The provider response did not match the required schema.",
  invalid_provider_configuration: "The AI provider configuration is invalid.",
  provider_error: "The provider returned an error.",
};

export const ASSESSMENT_STATUS_LABELS = {
  observed: "Observed",
  inferred: "Inferred",
  not_assessed: "Not assessed",
  unable_to_determine: "Unable to determine",
};

export const EVIDENCE_STRENGTH_LABELS = {
  strong: "Strong evidence",
  moderate: "Moderate evidence",
  weak: "Weak evidence",
};

export const CHECK_STATUS_LABELS = {
  observed: "Observed",
  inferred: "Inferred",
  not_assessed: "Not assessed",
  unable_to_determine: "Unable to determine",
};

export const CHECK_OUTCOME_LABELS = {
  barrier: "Barrier found",
  pass: "No barrier found",
  unavailable: "Not assessed",
};

export function formatCategory(category) {
  return CATEGORY_LABELS[category] || category || "Unknown category";
}

export function formatProvider(provider) {
  if (!provider) return "Not recorded";
  return PROVIDER_LABELS[provider] || provider;
}

export function formatFallbackReason(reason) {
  if (!reason) return "";
  return FALLBACK_REASON_LABELS[reason] || reason.replace(/_/g, " ");
}

export function formatAssessmentStatus(status) {
  return ASSESSMENT_STATUS_LABELS[status] || status || "Unknown";
}

export function formatEvidenceStrength(strength) {
  if (!strength) return "Not recorded";
  return EVIDENCE_STRENGTH_LABELS[strength] || strength;
}

export function formatDetectionMethod(method) {
  if (!method) return "Not recorded";
  if (method === "deterministic_rule") return "Deterministic rule";
  if (method.startsWith("llm:")) {
    const provider = method.slice(4);
    return `AI model finding (${PROVIDER_LABELS[provider] || provider})`;
  }
  return method;
}

export function formatCheckStatus(status) {
  return CHECK_STATUS_LABELS[status] || status || "Unknown";
}

export function formatCheckOutcome(outcome) {
  return CHECK_OUTCOME_LABELS[outcome] || outcome || "Unknown";
}

export function formatPercent(value) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return "—";
  return `${Number.isInteger(numeric) ? numeric : numeric.toFixed(1)}%`;
}

export function formatDuration(ms) {
  const numeric = Number(ms);
  if (!Number.isFinite(numeric) || numeric < 0) return "—";
  if (numeric < 1000) return `${Math.round(numeric)} ms`;
  return `${(numeric / 1000).toFixed(1)} s`;
}

export function formatDate(isoString) {
  if (!isoString) return "Unknown date";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return String(isoString);
  try {
    return date.toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return date.toLocaleString();
  }
}
