function wrapText(context, text, maxWidth) {
  const words = String(text).split(/\s+/);
  const lines = [];
  let line = "";
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (line && context.measureText(candidate).width > maxWidth) {
      lines.push(line);
      line = word;
    } else {
      line = candidate;
    }
  }
  if (line) lines.push(line);
  return lines;
}

export async function downloadReportImage(scan, language, t) {
  if (document.fonts?.ready) await document.fonts.ready;
  const fontFamily = language === "si"
    ? '"Noto Sans Sinhala", sans-serif'
    : language === "ta"
      ? '"Noto Sans Tamil", sans-serif'
      : '"DM Sans", sans-serif';
  const canvas = document.createElement("canvas");
  canvas.width = 1200;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("Unable to create report image.");

  const links = scan.kind === "message"
    ? scan.links.filter((link) => link.result).map((link) => link.result.url)
    : [scan.url];
  const lines = [
    { text: "PhishGuard", size: 34, color: "#c1e8ff", bold: true },
    { text: scan.kind === "message" ? t.message.title : t.result.found, size: 22, color: "#c1e8ff", bold: true },
    { text: `${t.risk[scan.riskLevel]} · ${scan.score}/100`, size: 18, color: "#9fc5e4", bold: true },
    { text: `${t.result.assessment}: ${scan.explanation}`, size: 16, color: "#c1e8ff" },
    { text: `${t.actions.safePreview}:`, size: 17, color: "#c1e8ff", bold: true },
    ...links.map((url) => {
      try {
        const parsed = new URL(url);
        return { text: `${parsed.hostname}${parsed.pathname || "/"}`, size: 15, color: "#7da0ca" };
      } catch {
        return { text: url, size: 15, color: "#7da0ca" };
      }
    }),
    ...(scan.reasons ?? []).map((reason) => ({ text: `• ${reason.text}`, size: 15, color: "#7da0ca" })),
    { text: `${t.result.scanned}: ${new Date(scan.scannedAt).toLocaleString(language)}`, size: 13, color: "#7da0ca" },
  ];

  const content = [];
  for (const item of lines) {
    context.font = `${item.bold ? "600" : "400"} ${item.size}px ${fontFamily}`;
    content.push(...wrapText(context, item.text, 1100).map((text) => ({ ...item, text })));
  }
  const height = Math.max(420, 72 + content.reduce((total, item) => total + item.size + 19, 0));
  canvas.height = height;
  context.fillStyle = "#021024";
  context.fillRect(0, 0, canvas.width, canvas.height);
  let y = 52;
  for (const item of content) {
    context.font = `${item.bold ? "600" : "400"} ${item.size}px ${fontFamily}`;
    context.fillStyle = item.color;
    context.fillText(item.text, 50, y);
    y += item.size + 19;
  }

  const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
  if (!blob) throw new Error("Unable to export report image.");
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = "phishguard-report.png";
  link.click();
  URL.revokeObjectURL(objectUrl);
}
