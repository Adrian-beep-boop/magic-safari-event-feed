# The service never fetches; agents do all ingestion

Two sources (Quicket, TicketBee) publish clean schema.org JSON-LD that Python could parse directly, which argues for building source adapters into the service. We chose instead that the service makes **no outbound requests**: agents fetch every source, read JSON-LD or extract from messy pages, decide which edition each listing belongs to, and write through one endpoint, `POST /claims`. This keeps one write path and one place where matching judgement happens, keeps the API source-agnostic (a new source is a runbook, not a deploy), and is what the brief asks for: agents doing the data processing through the API.

## Considered options

- **Service-side adapters for structured sources, agents for the rest.** Deterministic and cheap for Quicket and TicketBee, but adds an adapter layer, scheduling, and a second write path whose matching logic would have to agree with the agent's. Rejected.

## Consequences

- The agent does some mechanical JSON-LD reading. It is cheap (Haiku sub-agents), and a helper script in `agents/` can take it over if it proves repetitive, still writing through the API.
- Relevance filtering (Overstrand only) happens in the agents, before anything is posted.
