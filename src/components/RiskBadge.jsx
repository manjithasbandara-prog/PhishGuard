import { CircleHelp, ShieldCheck, ShieldAlert, ShieldX } from "lucide-react";

const riskDetails = {
  safe: { label: "Safe", Icon: ShieldCheck },
  suspicious: { label: "Suspicious", Icon: ShieldAlert },
  dangerous: { label: "Dangerous", Icon: ShieldX },
  unknown: { label: "Unknown", Icon: CircleHelp },
};

export default function RiskBadge({ riskLevel, compact = false, labels }) {
  const detail = riskDetails[riskLevel] ?? riskDetails.unknown;
  const { Icon } = detail;
  return (
    <span className={`risk-badge risk-${riskLevel}${compact ? " risk-compact" : ""}`}>
      <Icon size={compact ? 14 : 16} aria-hidden="true" />
      {labels?.[riskLevel] ?? detail.label}
    </span>
  );
}
