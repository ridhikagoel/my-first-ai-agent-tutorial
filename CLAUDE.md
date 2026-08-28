# "My First AI Agent" Tutorial

**Category:** Learning Projects · **Source #41** · **Skill it proves:** Teaching ability

## Build status: DONE

Built and run end-to-end for real. The agent ([`agent.py`](agent.py), ~40-line loop) runs on
two zero-cost backends — the `claude` CLI (default, no API key) and local Ollama — with one
mock tool. `demo.py` regenerates all 6 committed transcripts in [`transcripts/`](transcripts/);
`make_chart.py` regenerates the money chart. The narrated walkthrough is [TUTORIAL.md](TUTORIAL.md).

Real finding that shaped the project: the loop is trivial; the model's *decide-whether-to-call*
step is the hard part and is capped by model quality. `llama3.2:3b` fails it three reproducible
ways (over-calls, contaminates its answer with a stray tool result, fakes the tool-call format
as text), which is why the default model is `claude` / `qwen2.5:3b` and not `llama3.2` like
every other project in this workspace. The `llama3.2` runs are kept as the "what broke" exhibit.

## Why this matters for senior/principal AI PM
Being able to teach a technical concept clearly to someone less technical is a real
differentiator in cross-functional influence — and writing a genuinely good tutorial forces you
to actually understand the concept well enough to explain it, not just use it. This project
proves both: real technical fluency AND the ability to make it legible to someone earlier in
their journey.

## What to build (MVP scope)
A from-scratch, runnable tutorial that builds the simplest possible "agent" (an LLM call in a
loop with one tool it can call) and explains every piece in plain language for a reader with no
agent-building background — a PM, not an engineer.

- Build the actual agent: a minimal loop where an LLM decides whether to call a single tool
  (e.g. a calculator function, or a "look up the weather" mock) or respond directly, runs the
  tool if called, feeds the result back, and produces a final answer.
- No agent framework (LangChain, etc.) — build the loop yourself in plain code, since the whole
  point is showing the reader (and yourself) what a framework is actually doing under the hood.
- Write the tutorial as a narrated walkthrough (markdown or notebook) that explains, in order:
  what a "tool call" actually is at the API level, why the loop exists, what happens on each
  iteration with a concrete example transcript, and where this simple version would break for a
  real production agent.
- Include a "try it yourself" section with a different tool the reader can add, to make the
  tutorial genuinely hands-on rather than read-only.

## Suggested stack
Python, one LLM API with native tool-calling support (OpenAI or Anthropic), Jupyter notebook or
well-structured markdown + script for the tutorial format.

## Core requirements
- Built from primitives, no agent framework — this is a companion piece to
  `rag-from-scratch-pm-guide` in spirit: understanding over convenience.
- Every code block is explained in plain language before or after it, assuming no prior
  agent-building knowledge.
- Includes a real example transcript (actual model output, not a fabricated one) walked through
  step by step.

## Tradeoffs (required — do not skip)
Documented in full in [README.md](README.md#design-decisions-tradeoffs) and
[TUTORIAL.md §9](TUTORIAL.md#9-design-decisions-what-i-changed-and-why). Summary of the real
decisions changed from the default:
1. Demo tool is `get_weather`, not a calculator — a calculator teaches "agents are for what the
   LLM is bad at," which is the wrong mental model, and doesn't force the decide-to-call issue.
2. `get_weather` is a deterministic mock, not a live API — so transcripts reproduce and a
   broken tutorial means a broken loop, not a 401.
3. Default model is `claude` / `qwen2.5:3b`, **not** `llama3.2` (the portfolio default) —
   forced by `llama3.2:3b` failing the decide-to-call step three reproducible ways.
4. Native tool calling on the Ollama path, prompt-based on the Claude path — on purpose, to
   show that native function calling is a convenience layer over "ask for JSON, parse, loop."
5. Deliberately left out: multi-tool selection, parallelism, memory, context management,
   retries, guardrails, structured output — each buries the one idea in a *first* tutorial.

## Definition of done
- [x] The agent runs end-to-end with a real tool call, real model output shown (6 transcripts)
- [x] Tutorial is readable and complete for someone with no agent-building background
- [x] Includes a working "try it yourself" extension exercise (add `get_time`, TUTORIAL §10)
- [x] Tradeoffs section documenting real decisions changed and why (README + TUTORIAL §9)
- [x] `.env.example`; no secrets committed (no key needed on either backend)

## Portfolio pitch
"Wrote and built a from-scratch 'first AI agent' tutorial with no framework, narrated for a
non-technical PM audience — proof of both technical fluency and the ability to teach it clearly."
