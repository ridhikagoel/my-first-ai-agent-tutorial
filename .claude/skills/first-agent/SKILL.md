---
name: first-agent
description: >-
  Teach what an AI agent actually is by building or walking through the smallest possible one:
  a language model in a loop with one tool it can choose to call, no framework. Explains what a
  tool call is at the API level, why the loop exists, and where a toy agent breaks for
  production - for a non-engineer. Use when someone asks "how do AI agents work", "what is an
  agent / tool call / function calling", "help me build a minimal agent from scratch", "explain
  agent.py", or wants the loop that LangChain / the Agents SDK wraps explained from first
  principles.
---

# Explain / build a first AI agent

The zero-setup companion to this repo's [TUTORIAL.md](../../../TUTORIAL.md) and
[`agent.py`](../../../agent.py). Use it to teach the agent loop, or to help someone build one.
The audience is usually a PM or a technical-but-not-agent-experienced person — calibrate to
that unless told otherwise.

## The one idea, and it's small

**An agent is a language model call inside a loop, where the model can ask your code to run
functions and see the results before it answers.** Everything else — frameworks,
orchestration, "memory", tool registries — is convenience on top of that loop. Do not let the
explanation drift into framework features before the loop itself is solid.

## The opinions this carries (keep them)

- **Most of an agent is not "the AI".** One model call, reused each turn. Everything else is
  ordinary code: seed a list, check the reply, run a function, append the result, loop.
  Listeners consistently over-estimate the model's share.
- **A "tool call" is just structured output.** The model does not run anything. It emits JSON
  that says "please run `get_weather` with `city='Oslo'`". Your code decides whether to honor
  it. Native "function calling" APIs give you that JSON as a typed field; you can get the same
  effect by asking for JSON in the prompt and parsing it.
- **The loop is easy. The decide-to-call step is the hard part**, and it's capped by model
  quality. A weak model (e.g. `llama3.2:3b`) over-calls, contaminates its answer with stray
  results, or fakes the tool-call format as text. Test the real schema against the candidate
  model before committing to it.
- **"Add an agent" is not one decision.** A single-tool read-only agent is a weekend. A
  multi-tool agent that can *act* needs tool selection, permission gates, and error recovery,
  and has a reliability ceiling set by model choice.

## If they want it explained

Walk the loop in this order (this is TUTORIAL.md §1–6 compressed):

1. **Why**: a plain LLM call can't know live/private data and can't do anything. Tools fix both.
2. **What a tool is**: a spec (JSON the model reads) + a function (code that runs). They must
   agree.
3. **What a tool call is at the API level**: the two reply shapes — plain text, or a
   `tool_calls` request. Show both as JSON.
4. **Why the loop**: one model call isn't enough — call 1 asks for the tool, your code runs
   it, call 2 uses the result. You don't know how many rounds in advance.
5. **The loop itself**: seed `messages[]` → call model → if text, done → if tool call, run it,
   append result, repeat → cap with `MAX_STEPS`.
6. **A real transcript**: use [`transcripts/01_wear_oslo.md`](../../../transcripts/01_wear_oslo.md)
   — 5 messages, 2 model calls, 1 tool run. Then the failure transcripts (04–06) for what
   breaks.

If the repo is present, run it live: `python3 agent.py "What should I wear in Oslo today?"`
and read the trace. Then `python3 agent.py --backend ollama --model llama3.2 "What is 17
times 4?"` to show a model faking the format.

## If they want to build one

Do not reach for a framework. Build these four pieces in plain code:

1. **One tool** — a function + its JSON spec. Pick a tool that returns information the model
   *cannot know* (live data), not a calculator (which teaches the wrong lesson and makes the
   decide-to-call step ambiguous). A deterministic mock is fine and better for a first build.
2. **`call_model(messages, tools)`** — the only function that talks to a model. Returns one
   normalised message: `{content, tool_calls}`. Keep provider details inside it.
3. **The loop** — `for step in range(MAX_STEPS)`: call model, append reply; if no `tool_calls`
   return the text; else run each requested function (guard unknown names and exceptions —
   return an error, don't crash), append results, continue.
4. **A visible trace** — print each step so they can watch the `messages` list grow.

Then have them add a second tool (`get_time(timezone)`) and watch tool *selection* start to
matter — [TUTORIAL.md §10](../../../TUTORIAL.md). That's the exercise that makes it stick.

## Don't

- Don't present frameworks as necessary. They add parallelism, retries, tracing, memory, and a
  tool registry around *this same loop*.
- Don't skip the failure modes. "Here's a demo where it works" is the thing this project
  exists to counter.
- Don't let "memory" sound mysterious — it's the `messages` list, re-sent every turn.
