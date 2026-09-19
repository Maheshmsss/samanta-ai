const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function handleResponse(response) {
  if (!response.ok) {
    let detail = "Something went wrong. Please try again.";
    try {
      const data = await response.json();
      detail = data.detail || detail;
    } catch {
      // response wasn't JSON, keep default message
    }
    throw new ApiError(detail, response.status);
  }
  return response.json();
}

export async function checkHealth() {
  const response = await fetch(`${API_BASE_URL}/api/health`);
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

export async function getAnalysis(analysisId) {
  const response = await fetch(`${API_BASE_URL}/api/analysis/${analysisId}`);
  return handleResponse(response);
}

export async function getGuidelines() {
  const response = await fetch(`${API_BASE_URL}/api/guidelines`);
  return handleResponse(response);
}

export { ApiError };
