# JARVIS — A Minimal AI Agent

JARVIS is a local-first, CLI-based AI agent with handy tools (shell, file I/O, web search/fetch, system info). It can use OpenAI/OpenRouter/Ollama or fall back to a local deterministic responder, so it runs even without credentials.

## Quickstart

1) Install deps

```bash
pip install -r requirements.txt
```

2) (Optional) Configure a model

Create `.env` in the project root with any of these settings:

```
# Use OpenAI
OPENAI_API_KEY=sk-...
JARVIS_MODEL=gpt-4o-mini

# Or use OpenRouter
# OPENAI_API_KEY=sk-or-...
# OPENAI_BASE_URL=https://openrouter.ai/api/v1
# JARVIS_MODEL=anthropic/claude-3.5-sonnet

# Or use local Ollama (if running):
# OPENAI_BASE_URL=http://localhost:11434/v1
# JARVIS_MODEL=llama3.1
```

If nothing is set, JARVIS uses a local deterministic LLM fallback.

3) Run JARVIS

```bash
python -m jarvis chat
```

- Exit with `exit` or `Ctrl+C`.
- See help: `python -m jarvis --help`.

## Features

- Tools: search web, fetch URL, run shell, read/write files, list directories, system info
- ReAct-style planning loop with tool execution
- Safe shell by default; enable `--unsafe` to allow mutating commands
- Works without internet or API keys (deterministic fallback)

## Tests

```bash
pytest -q
```

## Notes

- Be careful with `--unsafe` shell. You are responsible for what commands run on your machine.
- This is a minimal educational agent, not production-hardened.