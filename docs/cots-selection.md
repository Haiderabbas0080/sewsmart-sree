# COTS / AI component selection (SS-22)

Version 2.0 uses ready-made components instead of building everything ourselves.

## AI service comparison (checked December 2026)

| Criterion | Google Gemini API | OpenAI API | Claude API (Anthropic) | Hugging Face open models |
| --- | --- | --- | --- | --- |
| Features | Text + image input (design photos), chat, JSON output | Text + image, chat, strong tooling | Text + image, chat, long context | Thousands of models; text similarity, image models; can run on our own server |
| Cost / free tier | Free tier for Flash models (rate-limited); pay-as-you-go after | Prepaid credits; no automatic free credits for new accounts | Pay per token; small Haiku model is low cost; no ongoing free tier | Model weights free; hosted inference has very small or no free monthly credit |
| Ease of use | REST + Python SDK, key from AI Studio in minutes | REST + Python SDK | REST + Python SDK | Python libraries; we host and scale it ourselves |
| Data privacy | Free-tier content may be used to improve Google products; paid tier is not | API data not used for training by default | API data not used for training by default | Best: data never leaves our server when self-hosted |
| Documentation | Very good | Very good | Very good | Good, varies by model |
| Vendor support | Google; large community | OpenAI; large community | Anthropic; growing community | Community; no SLA unless paid |

**Decision:** Google Gemini API is the main AI service for the AI stories that need a large model
(SS-13 design analysis, SS-17 chatbot, SS-18 review check): it is the only option with a usable free tier for a
student project and it accepts images. Personal data is removed before any call (see the AI Gateway) because the
free tier may use content to improve Google's products.

The first AI story (SS-12) uses **scikit-learn** in-process: it needs no key, works offline, is free, and keeps
customer data on our server. It is also the backup when Gemini is unavailable.

## Other components

| Component | Choice | Used by | Reason |
| --- | --- | --- | --- |
| ML library | scikit-learn (TF-IDF, cosine similarity) | SS-12, SS-16 | Free, mature, runs in the API process |
| Auth | python-jose (JWT) + bcrypt | SS-1, SS-2, SS-11 | Standard libraries, no extra service |
| Database | SQLite now → managed PostgreSQL | all | SQLAlchemy makes the switch a config change |
| Try-on hosting | Cloud GPU host (e.g. Hugging Face Spaces GPU) | SS-14 | The Python try-on model needs a GPU |
| Payments (later) | JazzCash / Easypaisa sandbox APIs | future story | Local wallets used by our users |

## Risks and backup plans

| Component | Risk | Backup plan |
| --- | --- | --- |
| Gemini API | Free-tier limits, price change, model retired, service down | AI Gateway with timeout + retry; fall back to v1.0 behaviour; switch provider behind the same gateway interface |
| Gemini API | Personal data sent to a third party | Gateway strips names, phone numbers and measurements; only design text/images are sent |
| scikit-learn | Breaking version change | Pin major version in requirements.txt; tests in CI |
| Try-on GPU host | Cost, cold starts, host down | Run on demand only; show "preview unavailable" and let the order continue |
| PostgreSQL host | Free tier limits | Daily backups; SQLite still works for demo |
| JWT libraries | Security issue in a dependency | Pin versions, update on advisories; short token life (SS-11) limits damage |
