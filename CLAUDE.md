# "My First AI Agent" Tutorial

**Category:** Learning Projects · **Source #41** · **Skill it proves:** Teaching ability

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
Change at least one of these from whatever an AI would default to, and document why in a
`## Tradeoffs` section in the tutorial:
- Which single tool you chose for the demo and why it's the clearest illustration of the
  tool-calling concept (not just the easiest to implement).
- How you decided how much to simplify vs. how much realism to keep — what did you deliberately
  leave out, and why that's the right call for a first tutorial.

## Definition of done
- [ ] The agent runs end-to-end with a real tool call, real model output shown
- [ ] Tutorial is readable and complete for someone with no agent-building background
      (have someone non-technical skim it if possible, note their feedback)
- [ ] Includes a working "try it yourself" extension exercise
- [ ] Tutorial has a `## Tradeoffs` section documenting a real decision you changed and why
- [ ] `.env.example`; no secrets committed

## Portfolio pitch
"Wrote and built a from-scratch 'first AI agent' tutorial with no framework, narrated for a
non-technical PM audience — proof of both technical fluency and the ability to teach it clearly."
