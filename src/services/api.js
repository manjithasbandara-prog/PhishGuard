export const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:5000").replace(/\/+$/, "");

function scanError(code, options) {
  const error = new Error(code, options);
  error.code = code;
  return error;
}

export async function scanUrl(url, lang = "en") {
  if (!url || typeof url !== "string") {
    throw new Error("A valid URL is required.");
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}/scan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, lang }),
    });
  } catch (error) {
    throw scanError("BACKEND_UNAVAILABLE", { cause: error });
  }

  const result = await response.json().catch(() => null);
  if (!response.ok) {
    throw scanError(response.status === 503 ? "MODEL_UNAVAILABLE" : "SCAN_FAILED");
  }

  if (
    !result
    || typeof result.id !== "string"
    || typeof result.url !== "string"
    || !Number.isInteger(result.score)
    || result.score < 0
    || result.score > 100
    || !["safe", "suspicious", "dangerous", "unknown"].includes(result.riskLevel)
    || typeof result.explanation !== "string"
    || !Array.isArray(result.reasons)
    || !result.reasons.every(
      (reason) => typeof reason?.code === "string"
        && typeof reason.params === "object"
        && reason.params !== null
        && !Array.isArray(reason.params)
        && typeof reason.text === "string",
    )
    || !Array.isArray(result.sources)
    || !result.sources.every(
      (source) => typeof source?.name === "string" && typeof source.flagged === "boolean",
    )
    || typeof result.scannedAt !== "string"
    || !Number.isFinite(Date.parse(result.scannedAt))
  ) {
    throw scanError("SCAN_FAILED");
  }

  return result;
}

export async function scanMessage(text, lang = "en") {
  if (!text || typeof text !== "string") {
    throw new Error("A message is required.");
  }
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/scan-message`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, lang }),
    });
  } catch (error) {
    throw scanError("BACKEND_UNAVAILABLE", { cause: error });
  }
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    throw scanError(response.status === 503 ? "MODEL_UNAVAILABLE" : "MESSAGE_SCAN_FAILED");
  }
  if (
    !result
    || typeof result.id !== "string"
    || result.kind !== "message"
    || result.text !== text
    || !Number.isInteger(result.score)
    || result.score < 0
    || result.score > 100
    || !["safe", "suspicious", "dangerous", "unknown"].includes(result.riskLevel)
    || !Array.isArray(result.patterns)
    || !result.patterns.every(
      (pattern) => typeof pattern?.code === "string"
        && Number.isInteger(pattern.points)
        && Array.isArray(pattern.matches)
        && pattern.matches.every(
          (match) => typeof match.phrase === "string"
            && Number.isInteger(match.start)
            && Number.isInteger(match.end)
            && match.start >= 0
            && match.end <= text.length
            && match.start < match.end,
        ),
    )
    || !Array.isArray(result.links)
    || !result.links.every(
      (link) => typeof link.text === "string"
        && Number.isInteger(link.start)
        && Number.isInteger(link.end)
        && link.start >= 0
        && link.end <= text.length
        && link.start < link.end
        && (link.result || typeof link.error === "string"),
    )
    || typeof result.explanation !== "string"
    || typeof result.scannedAt !== "string"
    || !Number.isFinite(Date.parse(result.scannedAt))
  ) {
    throw scanError("MESSAGE_SCAN_FAILED");
  }
  return result;
}

async function requestJson(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, options);
  } catch (error) {
    throw scanError("BACKEND_UNAVAILABLE", { cause: error });
  }
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    const error = scanError("REQUEST_FAILED");
    error.status = response.status;
    error.details = result?.error;
    throw error;
  }
  return result;
}

export async function loadDashboard(lang = "en") {
  return requestJson(`/dashboard?lang=${encodeURIComponent(lang)}`);
}

export async function submitReport({ url, category, note }) {
  return requestJson("/report", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, category, note }),
  });
}

export async function loadAdminReports(password, status = "pending") {
  return requestJson(`/admin/reports?status=${encodeURIComponent(status)}`, {
    headers: { Authorization: `Bearer ${password}` },
  });
}

export async function reviewAdminReport(password, reportId, status) {
  return requestJson(`/admin/reports/${reportId}`, {
    method: "PATCH",
    headers: {
      Authorization: `Bearer ${password}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ status }),
  });
}
