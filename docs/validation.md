# Validation

Validated November 30, 2026 with Python 3.12.14.

- `python -m pytest -q tests`: **18 passed**.
- Actual installed LangGraph and SQLite checkpointer tested: interruption, database reopen, resume approval, and budget retry cap.
- Offline CLI smoke: Cincinnati → Chicago, two travelers, three nights, USD 2,000; synthetic estimate USD 1,075; paused for approval.
- Python compile check passed.
- CrewAI/Groq credentialed requests and live travel gateway/network calls were not executed. Streamlit UI source compiled but no browser UI automation was performed.

`demo-proposal.json` is a synthetic reproducible example, not a real fare or booking.
