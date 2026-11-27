# Applied AI engineering portfolio

I build AI applications that connect model outputs to concrete user workflows. The projects below cover tool calling, evaluation design, retrieval and software delivery.

## Minimo

Telegram AI assistant. **Stage** · Test alpha, November 2026. **Role** · Independent developer.

- Built the Telegram Mini App and its language-model integration. The tool loop supports permission-scoped file search and document generation, with per-run limits.
- On November 24, the test environment recorded 23 completed AI tasks across two accounts. A separate live-model smoke test extracted a value from a synthetic text attachment and identified the filename in a follow-up.
- Prepared 40 LLM evaluation cases with human-graded acceptance criteria and a protocol to record tool calls, latency and cost. A full run is pending.

## Document AI | Engineering standards and evidence

**Stage** · Engineering showcases with synthetic examples.

The RAG pipeline combines OCR, document extraction and PostgreSQL/pgvector retrieval to produce findings tied to sources. The validation-engine variant keeps evidence matching, rule-based status decisions and semantic review in separate stages.

I worked on routing a document assistant through a backend model service and on tests for check-queue monitoring.

[Document RAG showcase](https://github.com/xn0n/avtodor-rag-road-gost-showcase) · [Validation engine showcase](https://github.com/xn0n/avtodor-validation-engine-showcase)

## MANF-DiagnoCAR | Tool-assisted diagnostic research

**Stage** · Team research prototype with a synthetic showcase.

The prototype validates telemetry, forms hypotheses and gathers evidence through a five-role workflow. The evaluation design compares a multi-agent workflow with a single-model baseline.

I built backend components and the benchmark harness for the team prototype. The published example uses synthetic inputs to illustrate the workflow.

[Diagnostic research showcase](https://github.com/xn0n/manf-diagnocar-showcase)

## Borlak Digital | Assisted project workflows

**Stage** · Prototype with a synthetic workflow example.

The workspace brings requirements, scope, execution and review together. It combines deterministic checks with model-assisted review and gives the owner the delivery decision.

Related local prototype work covers multi-provider model routing, structured-output validation, bounded retries and fallback, and usage telemetry.

[Project workspace showcase](https://github.com/xn0n/borlakdigital-showcase)

## Research workflows and a B2B prototype

- [LCT Research Platform](https://github.com/xn0n/lct-research-platform-showcase) · Python/FastAPI and background jobs organize sources, claims and evidence. The documented analysis stage uses a deterministic stub.
- [KOMPAS](https://github.com/xn0n/kompas) · Turned client requirements into a Next.js B2B interface prototype with a service catalog, interactive infrastructure diagram and inquiry flow. The public snapshot demonstrates the interface with simulated submission.
- [Python Toolbox](./README.md) · Small Python projects for structured tender review, Telegram and media automation.
