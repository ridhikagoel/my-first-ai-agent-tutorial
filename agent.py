"""
A minimal AI agent: a language model in a loop with one tool it can choose to call.

No LangChain, no framework. The loop itself is ~35 lines; the rest is comments and
two small "how do I talk to a model" adapters. Read this file top to bottom
alongside TUTORIAL.md.

Run it:
    python3 agent.py "What should I wear in Oslo today?"
    python3 agent.py --backend ollama --model qwen2.5:3b "What's the capital of Japan?"
    python3 agent.py --backend ollama --model llama3.2 "Summarize Hamlet in two sentences."
"""

import argparse
import json
import re
import subprocess
import sys

import requests

from tools import TOOL_FUNCTIONS, TOOL_SPECS

MAX_STEPS = 6  # a hard cap so a confused model can't loop forever

SYSTEM_PROMPT = (
    "You are a helpful assistant. You can call the get_weather tool when the user "
    "asks about weather, temperature, or what to wear. Answer everything else "
    "directly from your own knowledge."
)

# ===========================================================================
# THE LOOP. This is the whole agent. It does not care which model it is talking
# to - `call_model` hides that. Its entire job: keep a list of messages, and keep
# re-sending it to the model until the model answers with text instead of asking
# for a tool.
# ===========================================================================
def run_agent(user_message, backend="claude", model=None, on_event=None):
    """
    Returns (final_answer, messages). `messages` is the full conversation array -
    look at it, it IS the agent's memory and there is nothing else.
    """
    emit = on_event or (lambda *_: None)

    # The conversation is just a list. The loop only ever appends to it.
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    emit("user", {"text": user_message})

    for step in range(MAX_STEPS):
        message = call_model(messages, backend, model)
        messages.append(message)  # remember what the model said, verbatim

        tool_calls = message.get("tool_calls")

        if not tool_calls:
            # No tool requested. This text is the final answer. Stop.
            answer = message.get("content", "")
            emit("final", {"step": step, "text": answer})
            return answer, messages

        # The model asked for one or more tools. Run each one, append its result
        # to the conversation, then loop so the model can read the results.
        for call in tool_calls:
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            emit("tool_call", {"step": step, "name": name, "args": args})

            fn = TOOL_FUNCTIONS.get(name)
            if fn is None:
                # The model asked for a tool that does not exist. Don't crash -
                # hand the error back and let it recover next turn. Smaller models
                # do this; see transcripts/04_llama32_overcalls.md.
                result = {"error": f"No tool named '{name}'.",
                          "available_tools": list(TOOL_FUNCTIONS)}
            else:
                try:
                    result = fn(**args)
                except Exception as exc:  # bad / missing args from the model
                    result = {"error": f"{type(exc).__name__}: {exc}"}

            emit("tool_result", {"step": step, "name": name, "result": result})
            messages.append({"role": "tool", "name": name, "content": json.dumps(result)})

    stopped = "[agent stopped: hit MAX_STEPS without a final answer]"
    emit("final", {"step": MAX_STEPS, "text": stopped})
    return stopped, messages


# ===========================================================================
# call_model: the ONE place a model is involved. Everything above is plain code.
#
# Input:  the whole conversation so far + the tools the model may use.
# Output: ONE normalised message: {"role": "assistant", "content": str,
#         "tool_calls": [...] or None}. `tool_calls` set  -> the model wants a tool.
#         `content` set             -> the model answered.
#
# Two backends. They reach the SAME loop above. That is the point of the tutorial:
# "native tool calling" is a convenience layer over "ask the model for structured
# output, parse it, loop."
# ===========================================================================
def call_model(messages, backend, model):
    if backend == "claude":
        return _call_claude(messages, model or "sonnet")
    if backend == "ollama":
        return _call_ollama(messages, model or "qwen2.5:3b")
    raise ValueError(f"unknown backend: {backend!r}")


def _call_ollama(messages, model):
    """
    Native tool calling. We hand Ollama the tool SPECS and it returns a
    structured `tool_calls` array for us. No parsing on our side.
    """
    resp = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": model,
            "messages": messages,
            "tools": TOOL_SPECS,
            "stream": False,
            "options": {"temperature": 0},  # deterministic, so transcripts reproduce
        },
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()["message"]


# The text protocol we ask Claude to follow, built from the same TOOL_SPECS so
# there is one source of truth for what the tool looks like.
def _tool_protocol():
    lines = ["You are an agent. You have these tools:\n"]
    for spec in TOOL_SPECS:
        f = spec["function"]
        params = ", ".join(f'{k}: {v["type"]}'
                           for k, v in f["parameters"]["properties"].items())
        lines.append(f'  {f["name"]}({params})')
        lines.append(f'      {f["description"]}')
    lines.append(
        "\nEach turn, reply with EXACTLY ONE of these, and nothing else:\n"
        '  CALL <tool_name> {"arg": "value"}      (to use a tool; one CALL line per tool)\n'
        "  FINAL <your answer for the user>       (when you are done)\n"
    )
    return "\n".join(lines)


def _call_claude(messages, model):
    """
    The `claude` CLI has no API-key-free way to expose our own get_weather to its
    native tool API, so we do tool calling the manual way: serialise the
    conversation to text, ask Claude to answer in a CALL/FINAL protocol, and
    PARSE its reply back into the same shape Ollama gave us. Same loop upstream.
    """
    transcript = [_tool_protocol(), "Conversation so far:", ""]
    for m in messages:
        role = m["role"]
        if role == "system":
            transcript.append(f"(system) {m['content']}")
        elif role == "user":
            transcript.append(f"USER: {m['content']}")
        elif role == "tool":
            transcript.append(f"TOOL {m.get('name', '?')} -> {m['content']}")
        elif role == "assistant":
            if m.get("tool_calls"):
                for c in m["tool_calls"]:
                    fn = c["function"]
                    transcript.append(f"ASSISTANT: CALL {fn['name']} {json.dumps(fn['arguments'])}")
            else:
                transcript.append(f"ASSISTANT: FINAL {m.get('content', '')}")
    prompt = "\n".join(transcript)

    proc = subprocess.run(
        ["claude", "-p", "--model", model, prompt],
        capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"claude CLI failed: {proc.stderr.strip() or proc.stdout.strip()}")
    reply = proc.stdout.strip()

    call_lines = re.findall(r'^\s*CALL\s+(\S+)\s+(\{.*\})\s*$', reply, re.MULTILINE)
    if call_lines:
        tool_calls = []
        for name, raw in call_lines:
            try:
                args = json.loads(raw)
            except json.JSONDecodeError:
                args = {}
            tool_calls.append({"function": {"name": name, "arguments": args}})
        return {"role": "assistant", "content": "", "tool_calls": tool_calls}

    # strip a leading "FINAL " if present
    text = re.sub(r'^\s*FINAL\s+', '', reply, count=1)
    return {"role": "assistant", "content": text}


# ---------------------------------------------------------------------------
# A readable console trace, so you can watch the loop go round.
# ---------------------------------------------------------------------------
def _print_event(kind, data):
    if kind == "user":
        print(f"\nUSER: {data['text']}")
    elif kind == "tool_call":
        print(f"  [step {data['step']}] model wants to call: "
              f"{data['name']}({json.dumps(data['args'])})")
    elif kind == "tool_result":
        print(f"  [step {data['step']}] tool returned:       {json.dumps(data['result'])}")
    elif kind == "final":
        print(f"  [step {data['step']}] model answered with text -> done\n")
        print(f"ANSWER: {data['text']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Minimal one-tool AI agent.")
    parser.add_argument("prompt", help="what to ask the agent")
    parser.add_argument("--backend", default="claude", choices=["claude", "ollama"],
                        help="claude (default) or ollama")
    parser.add_argument("--model", default=None,
                        help="model id (default: 'sonnet' for claude, 'qwen2.5:3b' for ollama)")
    parser.add_argument("--quiet", action="store_true", help="hide the step-by-step trace")
    args = parser.parse_args(argv)

    try:
        answer, messages = run_agent(
            args.prompt, backend=args.backend, model=args.model,
            on_event=None if args.quiet else _print_event,
        )
    except requests.exceptions.ConnectionError:
        sys.exit("Could not reach Ollama at localhost:11434. Is `ollama serve` running?")
    except FileNotFoundError:
        sys.exit("`claude` CLI not found. Install it, or use --backend ollama.")

    if args.quiet:
        print(answer)
    else:
        print(f"\n({len(messages)} messages in the conversation by the end)")


if __name__ == "__main__":
    main()
