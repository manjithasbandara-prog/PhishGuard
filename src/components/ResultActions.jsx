import { useState } from "react";
import { Check, Clipboard, Download } from "lucide-react";
import ReportForm from "./ReportForm.jsx";
import { downloadReportImage } from "../services/downloadReportImage.js";

function safePreview(url) {
  try {
    const parsed = new URL(url);
    return { domain: parsed.hostname, path: parsed.pathname || "/" };
  } catch {
    return { domain: url, path: "" };
  }
}

export default function ResultActions({ scan, language, t }) {
  const [shareStatus, setShareStatus] = useState("");
  const [downloadError, setDownloadError] = useState(false);
  const urls = scan.kind === "message"
    ? scan.links
      .filter((link) => link.result?.url)
      .map((link) => ({ url: link.result.url, count: link.result.communityReports?.count ?? 0 }))
    : [{ url: scan.url, count: scan.communityReports?.count ?? 0 }];
  const uniqueUrls = [...new Map(urls.map((link) => [link.url, link])).values()];
  const checklist = t.actions.checklists[scan.riskLevel] ?? t.actions.checklists.unknown;

  async function shareWarning() {
    const shareText = scan.kind === "message"
      ? t.actions.shareMessageText
      : t.actions.shareText;
    const firstDomain = uniqueUrls.length ? safePreview(uniqueUrls[0].url).domain : "";
    const message = shareText
      .replace("{{risk}}", t.risk[scan.riskLevel])
      .replace("{{score}}", scan.score)
      .replace("{{url}}", firstDomain);
    try {
      await navigator.clipboard.writeText(message);
      setShareStatus("copied");
    } catch {
      setShareStatus("failed");
    }
    window.setTimeout(() => setShareStatus(""), 2200);
  }

  async function downloadReport() {
    setDownloadError(false);
    try {
      await downloadReportImage(scan, language, t);
    } catch {
      setDownloadError(true);
    }
  }

  return (
    <section className="result-actions">
      <div className="result-section">
        <h2>{t.actions.checklistTitle}</h2>
        <ul className="action-checklist">
          {checklist.map((item) => <li key={item}>{item}</li>)}
        </ul>
      </div>
      <div className="result-tools-buttons">
        <button className="secondary-button" type="button" onClick={shareWarning}>
          {shareStatus === "copied" ? <Check size={16} /> : <Clipboard size={16} />}
          {shareStatus === "copied" ? t.actions.copied : shareStatus === "failed" ? t.actions.copyFailed : t.actions.share}
        </button>
        <button className="secondary-button" type="button" onClick={downloadReport}>
          <Download size={16} /> {t.actions.download}
        </button>
      </div>
      {downloadError ? <p className="form-error" role="alert">{t.actions.downloadError}</p> : null}
      {uniqueUrls.length ? (
        <section className="result-section safe-preview-section">
          <h2>{t.actions.safePreview}</h2>
          <div className="safe-preview-list">
            {uniqueUrls.map(({ url, count }) => {
              const preview = safePreview(url);
              return (
                <div className="safe-preview-card" key={url}>
                  <p><strong>{t.actions.domain}</strong><code>{preview.domain}</code></p>
                  <p><strong>{t.actions.path}</strong><code>{preview.path}</code></p>
                  <ReportForm url={url} initialReports={count} t={t} />
                </div>
              );
            })}
          </div>
        </section>
      ) : (
        <p className="privacy-note">{t.actions.noLinkToReport}</p>
      )}
    </section>
  );
}
