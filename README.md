# Travel Concierge — Multi-Agent Trip Planner

A Python travel planning portfolio project with independent budget validation, bounded search, persistent human approval, and optional LangGraph/CrewAI/Groq integrations. **No booking or payment functionality.**

The default works offline with clearly labeled synthetic flight, hotel and weather estimates. Optional live mode has adapters, not an assertion that Kiwi.com or Trivago expose a specific public MCP endpoint. You must supply a compatible gateway and credentials. No original project code or verified live credentials were provided.

## Quick start: no API keys

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e '.[test]'
pytest -q
travel-concierge plan 'origin=Cincinnati; destination=Chicago; departure=2027-06-01; returning=2027-06-04; travelers=iddaru; budget=2000'
# Copy the returned id. All commands use travel.sqlite unless --db is supplied.
travel-concierge show RUN_ID
travel-concierge resume RUN_ID approve
```

Choose future dates when running after June 2027. Offline input uses explicit semicolon-separated fields. `iddaru`, `mugguru`, `okaru`, `do log`, and `teen log` are normalized; arbitrary natural-language/romanized Telugu/Hindi input requires the optional Groq extractor. Normalization covers a small documented vocabulary, not full language understanding.

## Streamlit and agent workflow

```bash
pip install -e '.[app,test]'
streamlit run app.py
```

Choose **Offline SQLite** for the minimal engine or **LangGraph SQLite** for the actual graph. Both pause for explicit approval. Demo LangGraph uses deterministic specialists, avoiding LLM costs. Live mode constructs four CrewAI agents (flight, hotel, weather, reviewer) backed by Groq. Provider calls run in Python before each agent receives bounded normalized evidence; agents explain results and cannot modify computed prices or invoke arbitrary tools.

```mermaid
flowchart TD
  F[Flight specialist] --> H[Hotel specialist]
  H --> W[Weather specialist]
  W --> R[Itinerary review]
  R -->|over budget, attempts remain| F
  R -->|proposal ready| A[Human approval interrupt]
  A -->|research, attempts remain| F
  A -->|approve or reject| E[Finish]
```

The graph uses `StateGraph`, `interrupt`, `Command(resume=...)`, and `SqliteSaver`. Search attempts persist across restarts and human re-search; the limit is three total, including automatic budget retries. Approval operates on the displayed persisted proposal. The interrupt node does not repeat provider calls on resume. The standalone CLI uses a lightweight SQLite engine with the same budget and review policy; it does not pretend to be LangGraph.

## Live integration setup

Export the variables in `.env.example` through your shell or deployment secret manager (`.env` is a template; the application does not automatically load it). In the UI choose LangGraph then Live integrations.

- `GROQ_API_KEY` and optional `GROQ_MODEL` configure four CrewAI specialists.
- `KIWI_MCP_URL`, `TRIVAGO_MCP_URL` must be trusted **HTTPS stateless JSON-RPC gateway endpoints**. Tokens are optional according to your gateway. Tool names are set by `KIWI_MCP_TOOL` and `TRIVAGO_MCP_TOOL`.
- Each gateway must accept `tools/call` with the trip fields, attempt, and `quote_basis`. Results must contain `structuredContent` or a text JSON object with numeric `price`, `currency: "USD"`, and optional `label`.
- Flight `price` is **all travelers, round trip**; hotel `price` is **all rooms, full stay**. Your gateway must map actual provider schemas and currency conversion before returning this contract. `MCPClient` does not implement initialization/session negotiation, SSE, or a full universal MCP transport.
- Open-Meteo uses its real geocoding and 16-day forecast APIs. Future trips outside the forecast horizon receive no date-specific weather. A forecast is not a climate normal or a promise of conditions.
- Live tool errors stop the request by default. The UI offers explicit opt-in **labeled synthetic fallbacks**; those results are marked not bookable. Groq failures are not silently replaced.

For natural-language extraction in Python:

```python
from travel_concierge.intent import validated_intent
trip = validated_intent("Two people from Cincinnati to Chicago June 1–4, 2027, total USD 2000", use_llm=True)
```

The LLM only proposes fields. Python rejects missing fields, past/reversed dates, invalid traveler counts, nonpositive/nonfinite budgets, and unsupported currencies. No implicit currency conversion occurs.

## Cost and reliability policy

Total = all-traveler return flight + full-stay hotel + USD 40/person/night daily allowance. Demo hotels assume two people per room, rounded up. The allowance is a planning assumption. Taxes, visas, airport transport, insurance and real availability need review. Approving an over-budget proposal is allowed as an explicit human decision and never books it.

Normalized quotes accept only known fields. Suspicious embedded instructions in labels are filtered and text is bounded. Agents have no external execution tools. This is defense in depth, **not a complete prompt injection guarantee**. Only configure endpoints you trust. SQLite files contain trip details; do not commit them. The UI is a local single-user portfolio demo, not an authenticated multi-user service. Do not expose it publicly without access controls and session isolation.

## Tests and validation status

`pytest -q` tests input rejection, romanized aliases, budgets for all travelers/nights, durable approval, three-attempt limits, mocked gateway calls, response filtering, and explicit fallback labels. `tests/test_graph.py` additionally tests actual SQLite LangGraph interrupt/resume when optional graph dependencies are installed; otherwise it is reported as skipped. CI installs the graph dependencies and runs both suites.

CrewAI/Groq and live Kiwi/Trivago/Open-Meteo network calls require external services and are **not end-to-end verified** by offline tests. See [docs/architecture.md](docs/architecture.md) for contracts and extension points.

## Repository layout

| Path | Purpose |
| --- | --- |
| `travel_concierge/models.py` | Independent validation |
| `travel_concierge/intent.py` | Extraction and language aliases |
| `travel_concierge/providers.py` | Demo, HTTP gateway, Open-Meteo, fallback adapters |
| `travel_concierge/agents.py` | Four constrained CrewAI specialists |
| `travel_concierge/graph.py` | LangGraph routing and approval interrupts |
| `travel_concierge/workflow.py` | Minimal SQLite demo engine |
| `app.py` | Streamlit UI |
| `tests/` | Core and optional graph tests |

## Publish under your GitHub account

Create an empty `travel-concierge` repository at GitHub, then from this directory:

```bash
git init -b main
git add .
git commit -m "Build budget-aware travel concierge"
git remote add origin https://github.com/GokulKrishnaVakkapatla/travel-concierge.git
git push -u origin main
```

This project was assembled as a new implementation; October 2026 from the supplied description is not asserted as a verified build date.

MIT licensed. No affiliation with Kiwi.com, Trivago, Groq, CrewAI or Open-Meteo.
