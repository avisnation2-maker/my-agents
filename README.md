# Multi-Agent Team

A Team Lead AI agent that orchestrates **ten specialist subagents**. You send one
message; the Team Lead plans the work, dispatches the right specialists in
parallel, has the result checked, and delivers one combined answer.

## The team

| Agent          | Job                                                              |
| -------------- | ---------------------------------------------------------------- |
| Team Lead      | Understands your request, dispatches work, assembles the answer  |
| Planner        | Turns a goal into an ordered plan with owners                    |
| Engineer       | Writes complete, production-quality code                         |
| Code Reviewer  | Reviews code for bugs, security, and clarity                     |
| Researcher     | Investigates questions, compares options, recommends             |
| Writer         | Drafts documents, emails, and reports                            |
| Data Analyst   | Analyzes data, shows calculations, states conclusions            |
| QA Tester      | Checks deliverables against the original request                 |
| Translator     | Translates and localizes text in any language                    |
| Summarizer     | Condenses long content into executive summaries                  |
| Project Manager| Turns reports into a status brief with next actions              |

## Run it locally

```bash
# Set MISTRAL_API_KEY in .env
uv run agents chat
```

## Deploy it (Mistral-managed)

The agent is hosted by Mistral: Mistral builds the pushed commit, runs the
worker, and stores the sessions. You keep nothing running.

```bash
git push
uv run agents deploy
```

After it prints `Agent multi-agent-team is live`, open the "Try the agent"
link it prints to chat with the team in the browser, or from any machine:

```bash
uv run agents chat multi-agent-team
```

## Talk to one specialist only

The Team Lead decides who works on what. To direct a specialist yourself,
just say so, for example: "Ask the engineer to write a Python script that
renames files by date" or "Have the translator convert this to Arabic".
