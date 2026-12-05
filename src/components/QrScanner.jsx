import { useState } from "react";
import jsQR from "jsqr";
import { QrCode } from "lucide-react";

export default function QrScanner({ onScan, disabled, t }) {
  const [error, setError] = useState("");
  const [reading, setReading] = useState(false);

  function handleFile(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) {
      setError(t.home.qrType);
      return;
    }
    setError("");
    setReading(true);
    const imageUrl = URL.createObjectURL(file);
    const image = new Image();
    image.onload = () => {
      try {
        const canvas = document.createElement("canvas");
        canvas.width = image.naturalWidth;
        canvas.height = image.naturalHeight;
        const context = canvas.getContext("2d", { willReadFrequently: true });
        if (!context) throw new Error("Canvas is unavailable.");
        context.drawImage(image, 0, 0);
        const imageData = context.getImageData(0, 0, canvas.width, canvas.height);
        const decoded = jsQR(imageData.data, imageData.width, imageData.height, {
          inversionAttempts: "attemptBoth",
        });
        if (!decoded?.data) {
          setError(t.home.qrNoCode);
          return;
        }
        onScan(decoded.data);
      } catch {
        setError(t.home.qrInvalid);
      } finally {
        URL.revokeObjectURL(imageUrl);
        setReading(false);
      }
    };
    image.onerror = () => {
      URL.revokeObjectURL(imageUrl);
      setReading(false);
      setError(t.home.qrInvalid);
    };
    image.src = imageUrl;
  }

  return (
    <section className="qr-card" aria-labelledby="qr-title">
      <div className="qr-card-heading">
        <span className="feature-icon"><QrCode size={19} /></span>
        <div>
          <h2 id="qr-title">{t.home.qrTitle}</h2>
          <p>{t.home.qrCopy}</p>
        </div>
      </div>
      <label className="qr-upload-button">
        {reading ? t.qr.decoding : t.home.qrChoose}
        <input
          type="file"
          accept="image/png,image/jpeg,image/webp"
          onChange={handleFile}
          disabled={disabled || reading}
          aria-label={t.home.qrChoose}
        />
      </label>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </section>
  );
}
