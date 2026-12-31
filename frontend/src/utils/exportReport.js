import {
  formatAssessmentStatus,
  formatCategory,
  formatCheckOutcome,
  formatCheckStatus,
  formatDate,
  formatDetectionMethod,
  formatDuration,
  formatEvidenceStrength,
  formatFallbackReason,
  formatPercent,
  formatProvider,
} from "./format";

const EXPORT_DISCLAIMER =
  "This report is produced by Samanta AI, an AI-assisted accessibility screening tool. " +
  "It describes barriers in the document, not in people. Findings are suggestions for human review, " +
  "not a legal or WCAG compliance certification.";

/** Escape untrusted report text before inserting it into exported HTML. */
export function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function safeSlug(value) {
  const base = String(value || "document")
    .replace(/\.[A-Za-z0-9]+$/, "")
    .replace(/[^A-Za-z0-9._-]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60);
  return base || "document";
}

export function exportFilename(report, extension) {
  const idPart = String(report?.analysis_id || "report").slice(0, 8);
  return `samanta-report-${safeSlug(report?.filename)}-${idPart}.${extension}`;
}

/** JSON export. Defensively strips any capability token if one were present. */
export function buildReportJson(report, exportedAt = new Date()) {
  const safeReport = { ...(report || {}) };
  delete safeReport.capability_token;
  return JSON.stringify(
    {
      export_schema: "samanta-report-v1",
      exported_at: exportedAt.toISOString(),
      disclaimer: EXPORT_DISCLAIMER,
      report: safeReport,
    },
    null,
    2,
  );
}

function renderBadgeList(barrier) {
  const items = [
    `<span class="badge">${escapeHtml(formatAssessmentStatus(barrier.assessment_status))}</span>`,
    `<span class="badge">${escapeHtml(formatEvidenceStrength(barrier.evidence_strength))}</span>`,
    `<span class="badge">${escapeHtml(formatDetectionMethod(barrier.detection_method))}</span>`,
  ];
  if (barrier.location) {
    items.push(`<span class="badge">Location: ${escapeHtml(barrier.location)}</span>`);
  }
  return items.join(" ");
}

function renderGuidelines(barrier) {
  const refs = Array.isArray(barrier.guideline_references)
    ? barrier.guideline_references
    : [];
  if (!refs.length) return "";
  const items = refs
    .map(
      (ref) =>
        `<li>[${escapeHtml(ref.key)}] ${escapeHtml(ref.title)} (v${escapeHtml(ref.version ?? 1)}, ${escapeHtml(
          ref.guidance_type || "samanta_guidance",
        )})</li>`,
    )
    .join("");
  return `<div class="guidance"><strong>Samanta guidance referenced:</strong><ul>${items}</ul></div>`;
}

function renderBarriers(barriers) {
  if (!Array.isArray(barriers) || barriers.length === 0) {
    return `<p class="muted">No barriers were flagged by the assessed checks.</p>`;
  }
  return barriers
    .map(
      (barrier) => `<article class="card">
  <p class="eyebrow">${escapeHtml(formatCategory(barrier.category))} · <span class="sev-${escapeHtml(
    barrier.severity,
  )}">${escapeHtml(barrier.severity)} severity</span></p>
  <h3>${escapeHtml(barrier.title)}</h3>
  <p>${escapeHtml(barrier.description)}</p>
  ${renderBadgeList(barrier)}
  ${barrier.evidence ? `<p class="quote"><strong>Evidence:</strong> ${escapeHtml(barrier.evidence)}</p>` : ""}
  ${barrier.recommendation ? `<p class="rec"><strong>Recommendation:</strong> ${escapeHtml(barrier.recommendation)}</p>` : ""}
  ${renderGuidelines(barrier)}
</article>`,
    )
    .join("\n");
}

function renderChecks(checks) {
  if (!Array.isArray(checks) || checks.length === 0) {
    return `<p class="muted">No registered check details were recorded for this report.</p>`;
  }
  const rows = checks
    .map(
      (check) => `<tr>
  <td>${escapeHtml(check.label || check.check_id)}</td>
  <td>${escapeHtml(formatCheckStatus(check.status))}</td>
  <td>${escapeHtml(formatCheckOutcome(check.outcome))}</td>
  <td>${escapeHtml(check.detail || "")}</td>
</tr>`,
    )
    .join("\n");
  return `<table>
  <thead><tr><th scope="col">Check</th><th scope="col">Status</th><th scope="col">Outcome</th><th scope="col">Detail</th></tr></thead>
  <tbody>${rows}</tbody>
</table>`;
}

function renderMissing(items) {
  if (!Array.isArray(items) || items.length === 0) return "";
  return `<section>
  <h2>Missing information</h2>
  <ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
</section>`;
}

function renderSuggestions(items) {
  if (!Array.isArray(items) || items.length === 0) return "";
  return `<section>
  <h2>Simplified language suggestions</h2>
  ${items
    .map(
      (item) => `<div class="card">
    <p class="muted"><strong>Original:</strong> ${escapeHtml(item.original)}</p>
    <p><strong>Suggested:</strong> ${escapeHtml(item.simplified)}</p>
  </div>`,
    )
    .join("\n")}
</section>`;
}

/**
 * Standalone, self-contained HTML report. Every dynamic value is escaped so
 * document text cannot inject markup or script into the exported file.
 */
export function buildReportHtml(report, { exportedAt = new Date() } = {}) {
  const r = report || {};
  const scoreBlock =
    typeof r.score === "number"
      ? `<p class="score">${escapeHtml(r.score)}<span> / 100</span></p><p class="label">${escapeHtml(
          r.score_label || "",
        )}</p>`
      : `<p class="score limited">Limited assessment</p><p class="label">No numeric score was issued because coverage is below 70%.</p>`;

  const fallbackBanner = r.fallback_flag
    ? `<div class="warning"><strong>Deterministic fallback was used.</strong> The requested provider (${escapeHtml(
        formatProvider(r.requested_provider),
      )}) was not used. Reason: ${escapeHtml(formatFallbackReason(r.fallback_reason) || "unknown")}${r.fallback_reason ? ` [${escapeHtml(r.fallback_reason)}]` : ""}. This report was generated by the offline deterministic checks, not a live AI model.</div>`
    : "";

  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Samanta AI Accessibility Audit Report</title>
<style>
  :root { color-scheme: light; }
  body { font-family: system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif; color: #0f172a; background: #ffffff; line-height: 1.55; margin: 0 auto; max-width: 860px; padding: 32px 20px 56px; }
  h1 { font-size: 1.7rem; margin: 0 0 6px; }
  h2 { font-size: 1.25rem; margin: 32px 0 12px; border-bottom: 1px solid #cbd5e1; padding-bottom: 6px; }
  h3 { font-size: 1.05rem; margin: 4px 0 8px; }
  p { margin: 6px 0; }
  .muted { color: #475569; }
  .eyebrow { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; color: #1c594c; font-weight: 700; }
  .meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 8px 20px; margin: 18px 0 8px; font-size: 0.88rem; }
  .meta dt { color: #475569; font-weight: 600; }
  .meta dd { margin: 0; overflow-wrap: anywhere; }
  .card { border: 1px solid #cbd5e1; border-radius: 10px; padding: 14px 16px; margin: 12px 0; break-inside: avoid; }
  .badge { display: inline-block; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 999px; padding: 2px 9px; margin: 2px 4px 2px 0; font-size: 0.78rem; }
  .quote { background: #f8fafc; border-left: 4px solid #64748b; padding: 8px 12px; border-radius: 4px; }
  .rec { background: #f0f9f6; border-left: 4px solid #20705d; padding: 8px 12px; border-radius: 4px; }
  .score { font-size: 2.4rem; font-weight: 800; margin: 0; }
  .score span { font-size: 1rem; font-weight: 500; color: #475569; }
  .score.limited { font-size: 1.6rem; color: #92400e; }
  .label { font-weight: 700; color: #1c594c; }
  .warning { background: #fffbeb; border: 1px solid #f59e0b; border-radius: 8px; padding: 12px 14px; margin: 14px 0; }
  .info { background: #f0f9f6; border: 1px solid #7fcab3; border-radius: 8px; padding: 12px 14px; margin: 14px 0; }
  .sev-high { color: #b91c1c; } .sev-medium { color: #92400e; } .sev-low { color: #166534; }
  .guidance { font-size: 0.85rem; margin-top: 8px; }
  .guidance ul { margin: 4px 0; padding-left: 20px; }
  table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
  th, td { border: 1px solid #cbd5e1; text-align: left; vertical-align: top; padding: 6px 8px; }
  th { background: #f1f5f9; }
  pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px; font-family: inherit; font-size: 0.86rem; }
  footer { margin-top: 32px; border-top: 1px solid #cbd5e1; padding-top: 12px; font-size: 0.8rem; color: #475569; }
  @media print { body { max-width: none; padding: 0; } .card { break-inside: avoid; } }
</style>
</head>
<body>
<header>
  <p class="eyebrow">Samanta AI</p>
  <h1>Accessibility Gap Audit Report</h1>
  <dl class="meta">
    <div><dt>Analysis ID</dt><dd>${escapeHtml(r.analysis_id)}</dd></div>
    <div><dt>Input</dt><dd>${escapeHtml(r.input_type || "text")}${r.filename ? ` (${escapeHtml(r.filename)})` : ""}</dd></div>
    <div><dt>Generated</dt><dd>${escapeHtml(formatDate(r.created_at))}</dd></div>
    <div><dt>Report expires</dt><dd>${escapeHtml(formatDate(r.expires_at))}</dd></div>
    <div><dt>Requested provider</dt><dd>${escapeHtml(formatProvider(r.requested_provider))}</dd></div>
    <div><dt>Actual provider</dt><dd>${escapeHtml(formatProvider(r.actual_provider))}</dd></div>
    <div><dt>Model</dt><dd>${escapeHtml(r.model_name || "Not recorded")}</dd></div>
    <div><dt>Analysis status</dt><dd>${escapeHtml(r.analysis_status || "completed")}</dd></div>
    <div><dt>Provider latency</dt><dd>${escapeHtml(formatDuration(r.provider_latency_ms))}</dd></div>
    <div><dt>Coverage</dt><dd>${escapeHtml(formatPercent(r.coverage_percent))} (${escapeHtml(
      r.assessed_checks ?? 0,
    )} of ${escapeHtml(r.total_checks ?? 12)} checks)</dd></div>
    <div><dt>Exported</dt><dd>${escapeHtml(exportedAt.toISOString())}</dd></div>
  </dl>
</header>
${fallbackBanner}
<section>
  <h2>Document summary</h2>
  <p>${escapeHtml(r.summary || "")}</p>
</section>
<section>
  <h2>Accessibility score</h2>
  ${scoreBlock}
  <p class="muted">${escapeHtml(r.overall_reasoning || "")}</p>
</section>
<section>
  <h2>Barriers found (${escapeHtml((r.barriers || []).length)})</h2>
  ${renderBarriers(r.barriers)}
</section>
${renderMissing(r.missing_information)}
${renderSuggestions(r.simplification_suggestions)}
<section>
  <h2>Assessment coverage and registered checks</h2>
  <p class="muted">Coverage: ${escapeHtml(formatPercent(r.coverage_percent))} — ${escapeHtml(
    r.coverage_status || "limited",
  )}. Checks marked "Not assessed" did not contribute to any score or deduction.</p>
  ${renderChecks(r.checks)}
</section>
${
  r.extracted_text_preview
    ? `<section><h2>Document text (preview)</h2><pre>${escapeHtml(r.extracted_text_preview)}</pre></section>`
    : ""
}
<footer>
  <p>${escapeHtml(EXPORT_DISCLAIMER)}</p>
  <p>Reports and their access tokens expire automatically. Exporting creates a local copy of this report on your device.</p>
</footer>
</body>
</html>
`;
}

function triggerDownload(filename, content, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.rel = "noopener";
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  link.remove();
  // Give the browser a moment to start the download before revoking.
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadReportJson(report) {
  const content = buildReportJson(report);
  triggerDownload(
    exportFilename(report, "json"),
    content,
    "application/json;charset=utf-8",
  );
}

export function downloadReportHtml(report) {
  const content = buildReportHtml(report);
  triggerDownload(
    exportFilename(report, "html"),
    content,
    "text/html;charset=utf-8",
  );
}

export function printReport() {
  window.print();
}

export { EXPORT_DISCLAIMER };
