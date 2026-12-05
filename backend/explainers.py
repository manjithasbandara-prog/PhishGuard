from concurrent.futures import ThreadPoolExecutor


class ExplanationProvider:
    def explain(self, *, risk_level, trusted, blocklisted, reason_codes, lang, context):
        raise NotImplementedError


class TemplateExplainer(ExplanationProvider):
    def __init__(self, templates):
        self.templates = templates

    def explain(self, *, risk_level, trusted, blocklisted, reason_codes, lang, context):
        if blocklisted:
            return self.templates["blocklisted"]
        if risk_level == "dangerous":
            return self.templates["dangerous"]
        if risk_level == "suspicious":
            return self.templates["suspicious"]
        if risk_level == "safe":
            return self.templates["safe"]
        if trusted:
            return self.templates["trusted_warning"]
        return self.templates["unknown"]


class LLMExplainer(ExplanationProvider):
    def __init__(self, api_key):
        self.api_key = api_key

    def explain(self, *, risk_level, trusted, blocklisted, reason_codes, lang, context):
        raise NotImplementedError("LLM explanations are not implemented.")


def generate_explanation(
    *,
    risk_level,
    trusted,
    blocklisted,
    reason_codes,
    lang,
    context,
    api_key,
    llm_explainer,
    template_explainer,
    timeout_seconds=5,
):
    if api_key:
        executor = None
        future = None
        try:
            executor = ThreadPoolExecutor(max_workers=1)
            future = executor.submit(
                llm_explainer.explain,
                risk_level=risk_level,
                trusted=trusted,
                blocklisted=blocklisted,
                reason_codes=reason_codes,
                lang=lang,
                context=context,
            )
            return future.result(timeout=timeout_seconds)
        except Exception:
            if future is not None:
                future.cancel()
        finally:
            if executor is not None:
                executor.shutdown(wait=False, cancel_futures=True)

    return template_explainer.explain(
        risk_level=risk_level,
        trusted=trusted,
        blocklisted=blocklisted,
        reason_codes=reason_codes,
        lang=lang,
        context=context,
    )
