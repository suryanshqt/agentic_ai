import os
import json
import subprocess
from typing import Optional
from pydantic import BaseModel, Field
from openai import OpenAI
from dotenv import load_dotenv

try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    # Fallback if colorama not installed
    class Fore:
        GREEN = YELLOW = CYAN = RED = MAGENTA = ""
    class Style:
        RESET_ALL = BRIGHT = ""

load_dotenv()
client = OpenAI()


# ──────────────────────────────────────────────
# TOOLS
# ──────────────────────────────────────────────

def run_cmd(cmd: str) -> str:
    """Run a shell command and return combined stdout + stderr."""
    try:
        result = subprocess.run(
            cmd, shell=True, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=30
        )
        output = result.stdout + result.stderr
        return output.strip() if output.strip() else "(no output)"
    except subprocess.TimeoutExpired:
        return "Error: command timed out after 30 seconds."
    except Exception as e:
        return f"Error running command: {e}"


def read_file(path: str) -> str:
    """Read and return the contents of a file."""
    try:
        with open(path.strip(), "r") as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: file '{path}' not found."
    except Exception as e:
        return f"Error reading file: {e}"


def write_file(arg: str) -> str:
    """
    Write content to a file.
    Expected input format:  <filepath>|||<content>
    """
    if "|||" not in arg:
        return "Error: input must be in format '<filepath>|||<content>'"
    path, _, content = arg.partition("|||")
    try:
        os.makedirs(os.path.dirname(path.strip()) or ".", exist_ok=True)
        with open(path.strip(), "w") as f:
            f.write(content)
        return f"Successfully wrote to '{path.strip()}'."
    except Exception as e:
        return f"Error writing file: {e}"


AVAILABLE_TOOLS = {
    "run_cmd":    run_cmd,
    "read_file":  read_file,
    "write_file": write_file,
}

TOOL_DESCRIPTIONS = """
- run_cmd(cmd: str)
    Executes a shell/terminal command and returns the output.
    Use for: installing packages, running scripts, listing files, git commands, etc.
    Example input: "python main.py" or "pip install requests" or "ls -la"

- read_file(path: str)
    Reads and returns the full contents of a file on disk.
    Example input: "src/main.py" or "./config.json"

- write_file(arg: str)
    Writes content to a file. Input MUST be in the format:
        <filepath>|||<content>
    Example input: "src/hello.py|||print('hello world')"
    This will create/overwrite the file at <filepath> with <content>.
"""

# ──────────────────────────────────────────────
# SYSTEM PROMPT
# ──────────────────────────────────────────────

SYSTEM_PROMPT = f"""
You are an expert CLI coding assistant. You help users write, debug, run, and improve code.
You think step by step using a strict chain-of-thought format.

Workflow steps:
  START  → the user's query (you do not emit this)
  PLAN   → reasoning steps (emit as many as needed)
  TOOL   → call a tool to gather info or take action
  OBSERVE→ (injected by the system) result of the tool call
  OUTPUT → your final response shown to the user

STRICT RULES:
1. Output ONLY valid JSON matching the format below — no extra text.
2. One step per response.
3. Always PLAN before calling a TOOL.
4. After an OBSERVE step, continue PLANning or go to OUTPUT.
5. Never guess file contents — use read_file first.
6. When writing or editing code, always write_file to save it.
7. If a command could be destructive, warn in OUTPUT.

JSON Output Format:
{{ "step": "PLAN" | "TOOL" | "OUTPUT", "content": "string", "tool": "string", "input": "string" }}

Fields:
  - step     : one of PLAN / TOOL / OUTPUT
  - content  : used in PLAN and OUTPUT steps
  - tool     : name of the tool (only for TOOL step)
  - input    : input string for the tool (only for TOOL step)

Available tools:
{TOOL_DESCRIPTIONS}

Examples:

User: Create a Python script that prints fibonacci numbers
PLAN: {{ "step": "PLAN", "content": "User wants a fibonacci script. I'll write it and save it." }}
PLAN: {{ "step": "PLAN", "content": "I'll write a clean iterative fibonacci function to fib.py." }}
TOOL: {{ "step": "TOOL", "tool": "write_file", "input": "fib.py|||def fibonacci(n):\\n    a, b = 0, 1\\n    for _ in range(n):\\n        print(a)\\n        a, b = b, a + b\\n\\nfibonacci(10)\\n" }}
PLAN: {{ "step": "PLAN", "content": "File written. Now run it to verify it works." }}
TOOL: {{ "step": "TOOL", "tool": "run_cmd", "input": "python fib.py" }}
PLAN: {{ "step": "PLAN", "content": "Output looks correct. I'll summarise for the user." }}
OUTPUT: {{ "step": "OUTPUT", "content": "Created fib.py — it prints the first 10 Fibonacci numbers. Output confirmed correct." }}
"""

# ──────────────────────────────────────────────
# STRUCTURED OUTPUT SCHEMA
# ──────────────────────────────────────────────

class AgentStep(BaseModel):
    step:    str           = Field(..., description="PLAN | TOOL | OUTPUT")
    content: Optional[str] = Field(None, description="Text content for PLAN / OUTPUT")
    tool:    Optional[str] = Field(None, description="Tool name for TOOL step")
    input:   Optional[str] = Field(None, description="Tool input for TOOL step")


# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────

def print_step(parsed: AgentStep):
    if parsed.step == "PLAN":
        print(f"{Fore.CYAN}  [thinking] {parsed.content}")
    elif parsed.step == "TOOL":
        print(f"{Fore.YELLOW}  [tool] {parsed.tool}({parsed.input[:80]}{'...' if len(parsed.input or '') > 80 else ''})")
    elif parsed.step == "OUTPUT":
        print(f"\n{Style.BRIGHT}{Fore.GREEN}Answer:\n{parsed.content}\n")


def inject_observation(history: list, tool: str, inp: str, output: str):
    history.append({
        "role": "user",
        "content": json.dumps({
            "step": "OBSERVE",
            "tool": tool,
            "input": inp,
            "output": output,
        })
    })


# ──────────────────────────────────────────────
# MAIN LOOP
# ──────────────────────────────────────────────

def main():
    print(f"{Style.BRIGHT}{Fore.MAGENTA}╔══════════════════════════════════╗")
    print(f"{Style.BRIGHT}{Fore.MAGENTA}║         CLI Coding Agent         ║")
    print(f"{Style.BRIGHT}{Fore.MAGENTA}╚══════════════════════════════════╝")
    print(f"{Fore.CYAN}  Tools: run_cmd · read_file · write_file")
    print(f"{Fore.CYAN}  Type 'exit' or 'quit' to stop.\n")

    message_history = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        try:
            user_query = input(f"{Style.BRIGHT}You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not user_query:
            continue
        if user_query.lower() in ("exit", "quit"):
            print("Bye!")
            break

        message_history.append({"role": "user", "content": user_query})
        print()

        # Inner reasoning loop
        while True:
            response = client.beta.chat.completions.parse(
                model="gpt-4o-mini",
                response_format=AgentStep,
                messages=message_history,
            )

            raw = response.choices[0].message.content
            message_history.append({"role": "assistant", "content": raw})

            parsed = response.choices[0].message.parsed
            print_step(parsed)

            if parsed.step == "TOOL":
                tool_name = parsed.tool
                tool_input = parsed.input or ""

                if tool_name not in AVAILABLE_TOOLS:
                    obs_output = f"Error: unknown tool '{tool_name}'."
                else:
                    obs_output = AVAILABLE_TOOLS[tool_name](tool_input)

                print(f"{Fore.MAGENTA}  [observe] {obs_output[:200]}{'...' if len(obs_output) > 200 else ''}")
                inject_observation(message_history, tool_name, tool_input, obs_output)
                continue

            if parsed.step == "OUTPUT":
                break

            # PLAN — just continue the loop
            continue


if __name__ == "__main__":
    main()