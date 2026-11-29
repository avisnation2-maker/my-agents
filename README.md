# Multi-Agent Team

A hosted chat app where **one Team Lead agent coordinates ten specialist agents**. You describe a
task in the chat box; the Team Lead plans the work, dispatches the right specialists in parallel
(planner, engineer, code-reviewer, researcher, writer, data-analyst, qa-tester, translator,
summarizer, project-manager), and returns one combined answer.

The app runs on the Mistral Apps platform: the model, the agent runtime, and the hosting are all
provided by the platform — no local AI model and no API key of your own is needed to use it.

## Layout

- `apps/web` — the chat page (TanStack Start). Talks to the API at `/api/team`.
- `apps/api` — the FastAPI backend. Hosts the agent team **in-process** with the Mistral Agents SDK
  (`apps/api/src/api/team_agents.py` defines the roster, `team_service.py` runs the sessions).
- `mistral.json` — the app manifest consumed by `mistral deploy`.

## API

| Endpoint | Purpose |
| --- | --- |
| `GET /api/team` | The team roster (name + job of every specialist). |
| `POST /api/team/chat` | Send a task. Returns `{ session_id, turn_id }`. |
| `GET /api/team/chat/{turn_id}` | Poll a turn's status: `running` / `completed` / `failed`. |
| `GET /api/health` | Liveness probe. |

## Development

```bash
bun install          # web + tooling
bash tools/gen-types.sh   # regenerate the web client from apps/api/openapi.json
bun run build        # build
bun run check        # type-check + drift gate
bun run test         # all tests
```

API tests alone: `uv run --package api-app pytest apps/api/tests -q`.
Local dev servers: `bun run dev:web` plus the api dev command in `mistral.json`.

## Deploy

```bash
mistral deploy
```

Requires a Mistral account authenticated with the `mistral` CLI.
