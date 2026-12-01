# Architecture and provider contract

The trusted core owns typed fields, budget arithmetic, retry limits and approval state. LLM output is advisory text. Search values are normalized before entering any agent context. The four CrewAI agents are single-task constrained specialists under LangGraph control; no agent delegation or arbitrary tool execution is enabled.

## Gateway contract

Example tool call (configure the tool name to your gateway):

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_flights","arguments":{"origin":"Cincinnati","destination":"Chicago","departure":"2027-06-01","returning":"2027-06-04","travelers":2,"budget":2000,"currency":"USD","attempt":1,"quote_basis":"all travelers, round trip, USD"}}}
```

Accepted result:

```json
{"jsonrpc":"2.0","id":1,"result":{"structuredContent":{"price":490,"currency":"USD","label":"Return flight, all travelers"}}}
```

Hotel results use the same shape with a full-stay all-room total. Raw tool content cannot select a different tool, endpoint, or execution command. Read limits are 1 MB, HTTP timeout is 20 seconds, and each search uses only the two configured tool names. Full MCP protocol sessions must be implemented upstream or by replacing the client.

## Persistence and approval

LangGraph state includes the validated trip, attempt, proposal, advisory notes, proposal history and status. SQLite is appropriate for a single-user local demo. Reopen `open_graph(path)` with the same thread ID and resume using `Command(resume="approve")`, `reject`, or `research`. Do not reuse thread IDs for different trips. A fresh trip receives a UUID. Each human re-search consumes one of the same three attempts.

Approval means accepting the stored estimate, not booking inventory. For a production deployment add authenticated sessions, optimistic approval versioning, expiry of quotes, encrypted storage, endpoint allowlists and secret management before exposing the service.

## References checked November 30, 2026

- [LangGraph interrupts and resumption](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [SqliteSaver API](https://reference.langchain.com/python/langgraph.checkpoint.sqlite/SqliteSaver)
- [CrewAI agents](https://docs.crewai.com/en/concepts/agents)
- [CrewAI tasks](https://docs.crewai.com/en/concepts/tasks)
- [Open-Meteo forecast API](https://open-meteo.com/en/docs)
- [MCP tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)

Optional dependencies have bounded major versions; run CI and a credentialed smoke test before upgrading them. The tested offline gateway is a deliberately narrower contract than universal MCP compatibility.
