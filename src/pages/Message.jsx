import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { LoaderCircle, MessageSquareText } from "lucide-react";
import { scanMessage } from "../services/api.js";

export default function Message({ onScanComplete, saveHistory, language, t }) {
  const [text, setText] = useState("");
  const [isScanning, setIsScanning] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function handleSubmit(event) {
    event.preventDefault();
    if (!text.trim()) {
      setError(t.message.empty);
      return;
    }
    if (text.length > 20000) {
      setError(t.message.tooLong);
      return;
    }
    setError("");
    setIsScanning(true);
    try {
      const scan = await scanMessage(text, language);
      onScanComplete(scan);
      navigate("/result");
    } catch (scanError) {
      setError(scanError?.code === "MODEL_UNAVAILABLE" ? t.app.modelUnavailable : t.message.error);
    } finally {
      setIsScanning(false);
    }
  }

  return (
    <main className="page-wrap message-page">
      <header className="feature-page-heading">
        <p className="eyebrow"><MessageSquareText size={14} /> {t.message.eyebrow}</p>
        <h1>{t.message.title}</h1>
        <p className="page-subtitle">{t.message.copy}</p>
      </header>
      <form className="message-form" onSubmit={handleSubmit}>
        <label htmlFor="message-input">{t.message.label}</label>
        <textarea
          id="message-input"
          rows={11}
          value={text}
          placeholder={t.message.placeholder}
          onChange={(event) => {
            setText(event.target.value);
            if (error) setError("");
          }}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? "message-privacy message-error" : "message-privacy"}
          disabled={isScanning}
        />
        <p className="message-privacy" id="message-privacy">
          {saveHistory ? t.message.privacyOn : t.message.privacyOff}
        </p>
        {error ? <p className="form-error" id="message-error" role="alert">{error}</p> : null}
        <button className="scan-button message-submit" type="submit" disabled={isScanning}>
          {isScanning ? <><LoaderCircle className="spin" size={18} /> {t.message.scanning}</> : t.message.submit}
        </button>
      </form>
    </main>
  );
}
