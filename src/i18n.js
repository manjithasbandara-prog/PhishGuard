import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./locales/en/translation.json";
import si from "./locales/si/translation.json";
import ta from "./locales/ta/translation.json";
import enFeatures from "./locales/en/features.json";
import siFeatures from "./locales/si/features.json";
import taFeatures from "./locales/ta/features.json";

export const supportedLanguages = ["en", "si", "ta"];
export const messages = { en, si, ta };
const featureMessages = { en: enFeatures, si: siFeatures, ta: taFeatures };

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    si: { translation: si },
    ta: { translation: ta },
  },
  lng: "en",
  fallbackLng: "en",
  interpolation: { escapeValue: false },
  initImmediate: false,
});

for (const language of supportedLanguages) {
  i18n.addResourceBundle(language, "translation", featureMessages[language], true, true);
}

export function getLocalizedAnalysis(features, riskLevel, language, reputationStatus = "not_configured") {
  const analysis = (messages[language] ?? messages.en).analysis;
  const reasons = [];

  if (features.has_ip) reasons.push(analysis.reasons.ipAddress);
  if (!features.has_https) reasons.push(analysis.reasons.insecureProtocol);
  if (features.suspicious_keyword_count > 0) reasons.push(analysis.reasons.keywords);
  if (features.url_length >= 100) reasons.push(analysis.reasons.longUrl);
  if (features.subdomain_count >= 2) reasons.push(analysis.reasons.subdomains);
  if (reputationStatus === "match") reasons.unshift(analysis.reasons.googleMatch);

  return {
    explanation: reputationStatus === "match" ? analysis.explanations.googleMatch : analysis.explanations[riskLevel],
    reasons: reasons.length ? reasons : [analysis.reasons.noNotableSignals],
  };
}
