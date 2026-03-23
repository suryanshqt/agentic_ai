# CLI Coding Agent (08_clicoderagent)

A small local CLI-based coding assistant that uses the OpenAI client to plan, call local tools, and produce structured JSON responses. It exposes three built-in tools you can drive interactively from the CLI: `run_cmd`, `read_file`, and `write_file`.

This README explains how to set up and run the script located at `08_clicoderagent/main.py`.

## What it does

- Prompts you for natural language queries in a loop.
- Uses the OpenAI API to produce a structured plan/tool-usage/output flow.
- Supports three workspace tools:
  - `run_cmd(cmd: str)` — run shell commands and return their output
  - `read_file(path: str)` — read a file and return contents or an error
  - `write_file(arg: str)` — write content to a file; input format: `<filepath>|||<content>`

The assistant emits one structured step at a time and may call tools during the conversation. It's intended as a local development aid.

## Prerequisites

- macOS / Linux / Windows with Python 3.8+
- A valid OpenAI API key
- (Recommended) a Python virtual environment for the project

The script uses the following Python packages (install either the specific packages or the project's requirements):

- openai (or the official OpenAI Python client installed as `openai`)
- pydantic
- python-dotenv
- colorama (optional; provides colored CLI output - falls back to plain text if missing)

Install them with pip if you don't have a global `requirements.txt` installed:

```bash
# from project root (recommended: with a virtualenv activated)
python -m pip install openai pydantic python-dotenv colorama
```

If your repo includes a `requirements.txt` at the root, you can also run:

```bash
python -m pip install -r requirements.txt
```

## Environment variables

Create a `.env` file in the project root or export the `OPENAI_API_KEY` in your shell. Example `.env`:

```ini
OPENAI_API_KEY=sk-...your-key...
```

The script loads environment variables via `python-dotenv`.

## Run (quick)

From the project root (recommended virtualenv active):

```bash
# activate your venv if you have one
source venv/bin/activate
# run the CLI agent
python 08_clicoderagent/main.py
```

## How to interact with the agent

- At the prompt, type any programming-related question or request (e.g., "Find and fix the failing tests" or "Add logging to src/foo.py").
- The agent will `PLAN`, optionally call tools (`TOOL` steps), show observations, and finally `OUTPUT` an answer.
- To stop: type `exit` or `quit`, or press `Ctrl+D` / `Ctrl+C`.

### Example usage of `write_file`

To create or overwrite `src/hello.py` with `print('hello')`, the agent issues a TOOL step with `write_file` and input like:

```
src/hello.py|||print('hello')\n
```

Note the triple-pipe separator `|||` between path and file contents.

## Troubleshooting

- "Missing OPENAI_API_KEY" or HTTP 400 errors: make sure `OPENAI_API_KEY` is exported or present in `.env`.
- `ModuleNotFoundError` for packages: install the dependencies listed above inside your venv.
- If the CLI shows garbled colors, the `colorama` package may be missing; it's optional and the script falls back to plain text.
- If tool commands time out, the `run_cmd` helper caps execution at 30 seconds — adjust in the source if you need longer-running commands.

## Files of interest

- `08_clicoderagent/main.py` — the interactive CLI agent implementation.

## Security / safety notes

- The agent executes arbitrary shell commands via `run_cmd` — do not run it in an untrusted environment.
- `write_file` will overwrite files without confirmation when the agent issues the command. Review outputs before running the tool in sensitive repositories.

## License and attribution

This folder is part of your personal workspace. Use as you see fit. If you share or publish, include proper attribution for third-party libraries.

---

If you want, I can also add a small example session transcript or a simple test harness that runs a canned prompt and verifies the output format. Want me to add that?
