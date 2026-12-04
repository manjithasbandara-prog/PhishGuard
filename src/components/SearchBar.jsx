import { useState } from "react";
import { ArrowRight, Link2, LoaderCircle } from "lucide-react";

export function normalizeUrl(value) {
  const candidate = value.trim();
  if (!candidate || /\s/.test(candidate)) return null;
  const withProtocol = /^[a-zA-Z][a-zA-Z\d+.-]*:/.test(candidate)
    ? candidate
    : `https://${candidate}`;

  try {
    const parsed = new URL(withProtocol);
    if (!["http:", "https:"].includes(parsed.protocol) || !parsed.hostname.includes(".")) {
      return null;
    }
    return parsed.toString();
  } catch {
    return null;
  }
}

export default function SearchBar({ onScan, isScanning, copy }) {
  const [value, setValue] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    const normalized = normalizeUrl(value);
    if (!normalized) {
      setError(value.trim() ? copy.invalid : copy.empty);
      return;
    }
    setError("");
    await onScan(normalized);
  }

  return (
    <form className="scan-form" onSubmit={handleSubmit} noValidate>
      <label className="sr-only" htmlFor="url-input">{copy.label}</label>
      <div className={`scan-input-wrap${error ? " input-error" : ""}`}>
        <Link2 className="input-link-icon" size={20} aria-hidden="true" />
        <input
          id="url-input"
          type="text"
          inputMode="url"
          autoComplete="url"
          placeholder={copy.placeholder}
          value={value}
          onChange={(event) => {
            setValue(event.target.value);
            if (error) setError("");
          }}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? "url-error" : undefined}
          disabled={isScanning}
        />
        <button className="scan-button" type="submit" disabled={isScanning}>
          {isScanning ? <><LoaderCircle className="spin" size={18} /> {copy.scanning}</> : <>{copy.scan} <ArrowRight size={17} /></>}
        </button>
      </div>
      {error ? <p className="form-error" id="url-error" role="alert">{error}</p> : null}
      {!error ? <p className="input-hint"><span className="lock-dot" /> {copy.hint}</p> : null}
    </form>
  );
}
