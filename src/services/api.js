export const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:5000").replace(/\/+$/, "");

function scanError(code, options) {
  const error = new Error(code, options);
  error.code = code;
  return error;
}

export async function scanUrl(url) {
  if (!url || typeof url !== "string") {
    throw new Error("A valid URL is required.");
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}/scan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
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
    || !result.reasons.every((reason) => typeof reason === "string")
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
