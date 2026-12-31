/**
 * Local report history.
 *
 * Reports are anonymous: the API returns a one-time high-entropy capability
 * token and stores only its SHA-256 hash. To keep /report/:analysisId
 * refresh-safe and to offer a local history list, the browser keeps that token
 * in localStorage together with non-sensitive display metadata. Tokens are
 * never placed in URLs and expire with the report (default 24 hours).
 */
const STORAGE_KEY = "samanta.reportHistory.v1";
export const MAX_HISTORY_ENTRIES = 25;

let memoryFallback = [];

function getStorage() {
  try {
    if (typeof window === "undefined" || !window.localStorage) return null;
    return window.localStorage;
  } catch {
    return null;
  }
}

function readRaw() {
  const storage = getStorage();
  if (!storage) return memoryFallback;
  try {
    const raw = storage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeRaw(entries) {
  const storage = getStorage();
  if (!storage) {
    memoryFallback = entries;
    return;
  }
  try {
    storage.setItem(STORAGE_KEY, JSON.stringify(entries));
  } catch {
    // Quota or private-mode failure: keep working in memory for this session.
    memoryFallback = entries;
  }
}

function isUsableEntry(entry) {
  return (
    entry &&
    typeof entry.analysis_id === "string" &&
    entry.analysis_id.length > 0 &&
    typeof entry.capability_token === "string" &&
    entry.capability_token.length > 0
  );
}

function isExpired(entry, now) {
  if (!entry.expires_at) return false;
  const expires = Date.parse(entry.expires_at);
  return Number.isFinite(expires) && expires <= now;
}

function sortNewestFirst(entries) {
  return [...entries].sort((a, b) => {
    const aTime = Date.parse(a.created_at || "") || 0;
    const bTime = Date.parse(b.created_at || "") || 0;
    return bTime - aTime;
  });
}

/** Return unexpired, well-formed history entries, newest first. */
export function loadHistory(now = Date.now()) {
  const cleaned = readRaw()
    .filter(isUsableEntry)
    .filter((entry) => !isExpired(entry, now))
    .slice(0, MAX_HISTORY_ENTRIES)
    .map((entry) => ({ ...entry }));
  return sortNewestFirst(cleaned);
}

export function getHistoryEntry(analysisId, now = Date.now()) {
  return (
    loadHistory(now).find((entry) => entry.analysis_id === analysisId) || null
  );
}

function persist(entries) {
  writeRaw(sortNewestFirst(entries).slice(0, MAX_HISTORY_ENTRIES));
}

/**
 * Store/update a report from an API response. Requires the one-time
 * capability_token returned by POST /api/analyze; without it the report
 * cannot be reopened, so nothing is stored.
 */
export function addHistoryEntry(report, now = Date.now()) {
  if (!report || !report.analysis_id || !report.capability_token) return null;
  const entry = {
    analysis_id: report.analysis_id,
    capability_token: report.capability_token,
    filename: report.filename || null,
    input_type: report.input_type || "text",
    created_at: report.created_at || new Date(now).toISOString(),
    expires_at: report.expires_at || null,
    score: typeof report.score === "number" ? report.score : null,
    score_label: report.score_label || null,
    actual_provider: report.actual_provider || null,
    requested_provider: report.requested_provider || null,
    fallback_flag: Boolean(report.fallback_flag),
    coverage_percent:
      typeof report.coverage_percent === "number" ? report.coverage_percent : null,
    coverage_status: report.coverage_status || null,
    summary: report.summary || null,
  };
  const existing = loadHistory(now).filter(
    (item) => item.analysis_id !== entry.analysis_id,
  );
  persist([entry, ...existing]);
  return entry;
}

/** Refresh non-sensitive metadata after re-fetching a report from the API. */
export function updateHistoryMetadata(report, now = Date.now()) {
  if (!report || !report.analysis_id) return null;
  const entries = loadHistory(now);
  const existing = entries.find((item) => item.analysis_id === report.analysis_id);
  if (!existing) return null;
  const updated = {
    ...existing,
    filename: report.filename ?? existing.filename,
    created_at: report.created_at || existing.created_at,
    expires_at: report.expires_at || existing.expires_at,
    score: typeof report.score === "number" ? report.score : null,
    score_label: report.score_label || null,
    actual_provider: report.actual_provider || existing.actual_provider,
    requested_provider: report.requested_provider || existing.requested_provider,
    fallback_flag: Boolean(report.fallback_flag),
    coverage_percent:
      typeof report.coverage_percent === "number"
        ? report.coverage_percent
        : existing.coverage_percent,
    coverage_status: report.coverage_status || existing.coverage_status,
    summary: report.summary || existing.summary,
  };
  persist(
    entries.map((item) =>
      item.analysis_id === updated.analysis_id ? updated : item,
    ),
  );
  return updated;
}

export function removeHistoryEntry(analysisId) {
  const entries = loadHistory().filter(
    (item) => item.analysis_id !== analysisId,
  );
  persist(entries);
}

export function clearHistory() {
  memoryFallback = [];
  const storage = getStorage();
  if (!storage) return;
  try {
    storage.removeItem(STORAGE_KEY);
  } catch {
    // ignore storage failures
  }
}
