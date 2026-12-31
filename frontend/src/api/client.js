const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

class ApiError extends Error {
  constructor(message, status, requestId) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.requestId = requestId || null;
  }
}

function extractDetail(data) {
  if (!data || data.detail === undefined) return null;
  if (typeof data.detail === "string") return data.detail;
  // FastAPI validation errors arrive as a list of objects.
  if (Array.isArray(data.detail)) {
    const messages = data.detail
      .map((item) => (item && typeof item.msg === "string" ? item.msg : null))
      .filter(Boolean);
    return messages.length ? messages.join(" ") : null;
  }
  return null;
}

async function handleResponse(response) {
  if (!response.ok) {
    let detail = "Something went wrong. Please try again.";
    try {
      const data = await response.json();
      detail = extractDetail(data) || detail;
    } catch {
      // response wasn't JSON, keep default message
    }
    throw new ApiError(
      detail,
      response.status,
      response.headers.get("X-Request-ID"),
    );
  }
  return response.json();
}

export async function checkHealth() {
  const response = await fetch(`${API_BASE_URL}/api/health`);
  return handleResponse(response);
}

export async function checkReady() {
  const response = await fetch(`${API_BASE_URL}/api/ready`);
  if (response.status === 503) {
    let detail = "The service is not ready yet.";
    try {
      const data = await response.json();
      detail = extractDetail(data) || detail;
    } catch {
      // ignore parse failure
    }
    throw new ApiError(detail, 503, response.headers.get("X-Request-ID"));
  }
  return handleResponse(response);
}

export async function analyzeText(text) {
  const formData = new FormData();
  formData.append("text", text);
  const response = await fetch(`${API_BASE_URL}/api/analyze`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(response);
}

export async function analyzeFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${API_BASE_URL}/api/analyze`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(response);
}

/**
 * Fetch a stored report. The capability token is sent only in the
 * X-Report-Token header (never in the URL or query string).
 */
export async function getAnalysis(analysisId, token) {
  const headers = {};
  if (token) headers["X-Report-Token"] = token;
  const response = await fetch(
    `${API_BASE_URL}/api/analysis/${encodeURIComponent(analysisId)}`,
    { headers },
  );
  return handleResponse(response);
}

export async function deleteAnalysis(analysisId, token) {
  const headers = {};
  if (token) headers["X-Report-Token"] = token;
  const response = await fetch(
    `${API_BASE_URL}/api/analysis/${encodeURIComponent(analysisId)}`,
    { method: "DELETE", headers },
  );
  return handleResponse(response);
}

export async function improveAnalysis(analysisId, token, findingId) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers["X-Report-Token"] = token;
  const response = await fetch(
    `${API_BASE_URL}/api/analysis/${encodeURIComponent(analysisId)}/improve`,
    {
      method: "POST",
      headers,
      body: JSON.stringify({ finding_id: findingId }),
    },
  );
  return handleResponse(response);
}

export async function getGuidelines() {
  const response = await fetch(`${API_BASE_URL}/api/guidelines`);
  return handleResponse(response);
}

export { ApiError, API_BASE_URL };
