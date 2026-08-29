# "My First AI Agent" Tutorial

> A question goes in. A language model in a loop decides whether to call one tool, your code
> runs the tool, the model reads the result and answers, and the answer comes out. Built from
> scratch, no framework, every piece explained.

## Overview

**The problem.** Agents come up in a lot of planning conversations now, but there is a wide
gap between people who can use one and people who can explain what one actually is. That gap
costs teams money. Systems get overbuilt, frameworks get adopted with no one knowing what
they do, timelines become guesswork, and no one can separate a hard agent problem from an
easy one.

**The goal.** Build the simplest possible working agent from scratch, with no frameworks, and
write the explanation that makes the mechanism clear to someone who has never built one. It
tests two things at once: understanding the technology well enough to reduce it to its core,
and being able to teach it.

**What it runs on.** Six real test conversations across three different models, one paid
commercial model and two small free ones. Every conversation in the repo is a real recorded
run. The agent has one tool available, a function that looks up the weather.

**How it works.**

```mermaid
flowchart TD
    Q[/"a question comes in"/]
    D{"the model decides:<br/>answer, or use the tool?"}
    T["your code runs the tool<br/>and feeds the result back"]
    A[/"final answer to the user"/]
    Q --> D
    D -->|"answer directly"| A
    D -->|"use the tool"| T
    T --> D
```

Roughly 40 lines of code and no external libraries. This loop is the thing every agent
framework is built around.

**Success metrics.** It runs from start to finish on real model output. Someone without a
technical background can follow the written walkthrough. The walkthrough includes a working
exercise the reader completes.

**Results.** All three were met. The main finding: the loop is the easy part. What decides
quality is whether the model reliably chooses to use the tool at the right moment, and that
varies sharply between models. The two small models each failed in a different way. One used
the tool when it should not have. One let an unrelated result corrupt the final answer. One
never called the tool at all and typed out text that only looked like a tool request. Those
failures became the centre of the write up, because a polished demo is exactly the thing this
project sets out to puncture.

---

This repo has two parts. [TUTORIAL.md](TUTORIAL.md) is the written walkthrough: what a tool
call is, why the loop exists, a real conversation shown one message at a time, what breaks,
and an exercise where you add a second tool. [`agent.py`](agent.py) is the runnable code,
about 40 lines of loop plus two model backends and a readable console trace. You can run it
against Claude with no API key, or against a small local model with Ollama.

See the parent [CLAUDE.md](../CLAUDE.md) for the wider portfolio.

## The problem

The explanations of agents tend to be either a marketing diagram or a tutorial that pulls in
a dozen libraries before it does anything. Neither one tells you what an agent actually is. So
it is hard to tell a hard agent problem from an easy one, hard to sanity check an estimate,
and hard to push back when someone says "we will just add an agent."

The mechanism is small. An agent is a call to a language model inside a loop, where the model
can ask your code to run functions and see the results before it answers. Everything else,
frameworks, orchestration, memory, tool registries, is convenience built on top of that loop.
Once you have written the loop yourself, the rest makes sense.

You would use this to get yourself or your team up to speed on what agents are before a
planning cycle, and to have an informed view on whether to build or buy instead of taking it
on faith.

## How it works

Seven steps. Only one of them is the model. Steps 2 and 5 are the same model call, and
everything else is ordinary code you would write yourself.

1. **Build the message list** *(code)*. A list of two messages: a system prompt ("you can call
   `get_weather`") and the user's question. This list is the agent's entire memory.
2. **Call the model** *(the model, one call)*. Send the whole list plus the tool description.
   The model replies with either plain text or a structured request to call a tool. Your code
   does not decide which. The model does.
3. **Answer? Stop.** *(code)* If the reply is plain text, that is the final answer. Return it.
4. **Tool call? Run it.** *(code)* Look up the requested function by name and call it with the
   model's arguments. Two guards: an unknown tool name returns an error instead of crashing,
   and a function that throws returns an error instead of crashing. Both happen with real
   models.
5. **Add the result and loop** *(code, back to step 2)*. Add the tool's return value to the
   list as a `tool` message and call the model again. Now it can use the result.
6. **Repeat until the model answers with text** *(code)*. One question might take 2 model
   calls, or 6. You do not know in advance, so you loop.
7. **Cap it** *(code)*. A hard limit on the number of steps so a confused model cannot loop
   forever.

```mermaid
flowchart TD
    IN[/"user question"/]:::data
    SEED["build the message list:<br/>system prompt + user question"]:::code
    CALL["call the model with<br/>the list + the tool description"]:::ai
    CHECK{"did the model<br/>ask for a tool?"}:::code
    RUN["run the requested function<br/>unknown name or bad args returns an error, no crash"]:::code
    APPEND["add the result to the list<br/>as a tool message"]:::code
    ANSWER[/"plain text answer"/]:::data
    CAP{"hit the<br/>step limit?"}:::code
    STOP[/"stop and say so"/]:::data

    IN --> SEED --> CALL --> CHECK
    CHECK -->|no| ANSWER
    CHECK -->|yes| RUN --> APPEND --> CAP
    CAP -->|no| CALL
    CAP -->|yes| STOP

    classDef data fill:#e8e8e8,stroke:#888,color:#111
    classDef code fill:#dbeafe,stroke:#3b82f6,color:#111
    classDef ai fill:#fde68a,stroke:#d97706,color:#111
```

That is it. `agent.py` is that diagram plus a `call_model` function that talks to either
Claude or Ollama, plus some console printing.

## What it ran on

Not a dataset. Six scenarios, each a single prompt run through the real agent. Transcripts
are in [`transcripts/`](transcripts/) and are regenerated by `python3 demo.py`.

| # | Prompt | Model | What it tests |
|---|---|---|---|
| [01](transcripts/01_wear_oslo.md) | "What should I wear in Oslo today?" | Claude | the simple case: one tool call, then an answer |
| [02](transcripts/02_helsinki_lisbon.md) | "Is it colder in Helsinki or Lisbon right now?" | Claude | two tool calls for one question |
| [03](transcripts/03_capital_japan.md) | "What's the capital of Japan?" | Claude | no tool needed, the model answers directly |
| [04](transcripts/04_llama32_overcalls_factual.md) | (same as 03) | llama3.2 | calling the tool when it should not |
| [05](transcripts/05_llama32_corrupts_output.md) | "Write me a one line haiku about coffee." | llama3.2 | a stray tool result corrupting the answer |
| [06](transcripts/06_llama32_fake_tool_call.md) | "What is 17 times 4?" | llama3.2 | faking the tool call format as plain text |

**Models:**

- **Claude**, through the `claude` command line tool on an existing subscription (no API
  key). This is the default. The command line tool does not expose Claude's built in tool
  feature without a key, so this path does tool calling by hand: it asks Claude for a `CALL`
  or `FINAL` line and reads it. Same loop.
- **`qwen2.5:3b`**, local, through Ollama. The recommended local option. A small model that
  handles the "should I call the tool" step cleanly.
- **`llama3.2` (3B)**, local, through Ollama. The "what broke" exhibit (see below).

**The tool.** `get_weather(city)` is a fake. It returns a made up forecast based on the
letters of the city name, so the transcripts come out the same every time and no API key is
needed. Swapping in a real weather service is a small change to one function and does not
touch the loop, which is the point. One limitation of the fake: the numbers are nonsense (0
degrees and cloudy in Oslo, "snow" for a city called "coffee"). That is on purpose. The
absurdity makes scenario 05's failure easy to spot.

## Results

The mechanism works, and it is small. Scenario 01, the full state of the agent at the end:

| # | role | content |
|---|---|---|
| 0 | `system` | *You can call the get_weather tool when the user asks about weather…* |
| 1 | `user` | `What should I wear in Oslo today?` |
| 2 | `assistant` | *tool call:* `get_weather({"city": "Oslo"})` |
| 3 | `tool` | `{"city": "Oslo", "temp_c": 0, "conditions": "cloudy"}` |
| 4 | `assistant` | "It's 0°C and cloudy in Oslo today, so dress warmly: a heavy winter coat, hat, gloves, and scarf. Layering is a good idea…" |

![the message list growing by one entry per step](outputs/message_array.png)

*An agent is a list of messages that grows by one entry each step, until the model replies
with text instead of a tool call. Two model calls, one tool run, five messages. That is a
complete run.*

**The thing worth remembering:** the loop is the easy part. What decides whether the agent is
reliable is the model's judgment about whether to call the tool and with what arguments, and
that varies a lot by model.

| Prompt | `llama3.2` (3B) | `qwen2.5:3b` / Claude |
|---|---|---|
| "What's the capital of Japan?" | calls `get_weather("Tokyo")` for no reason | answers "Tokyo" directly |
| "Write a haiku about coffee" | calls `get_weather("coffee")`, writes a haiku about snow | writes the haiku |
| "What is 17 times 4?" | prints `{"name": "Math", "parameters": {…}}` as its answer | answers "68" |

"We will use a small open model to keep costs down" is a decision you have to test against
your own setup, not assume.

## What broke (and how I handled it)

1. **`llama3.2` calls the tool when it should not.** Ask it the capital of Japan and it calls
   `get_weather("Tokyo")` first ([scenario 04](transcripts/04_llama32_overcalls_factual.md)).
   It treats "a tool exists" as "I have to use it." Usually harmless, since it ignores the
   useless result, but you pay the wait and the cost every time. Fix: changed the default
   model. `qwen2.5:3b` (same size, same speed, also free) does not do this.

2. **A stray tool result corrupts the answer.** "Write a haiku about coffee." `llama3.2`
   calls `get_weather("coffee")`, passing a drink as a city. The fake returns "snow", and the
   haiku it writes is *"Frosted coffee cup / Snowflakes gently falling slow…"*
   ([scenario 05](transcripts/05_llama32_corrupts_output.md)). Once a stray result is in the
   message list, the model cannot ignore it. This is how a real agent gives you a confident
   answer built on irrelevant retrieved text. Left as is, not fixed. It is a property of the
   model, and it is the clearest demonstration of why keeping the context clean matters.

3. **`llama3.2` fakes the tool call format as text.** "What is 17 times 4?" It prints
   `{"name": "Math", "parameters": {"city": "17", "op": "*", "b": "4"}}` as its answer
   ([scenario 06](transcripts/06_llama32_fake_tool_call.md)), never using the real `tool_calls`
   channel. The loop sees no tool call, treats the text as the final answer, and the user
   gets garbage. Left as is, and worth noting: Anthropic's own docs say Claude does the same
   thing if you run it with its thinking step turned off. This is not a small model problem.
   It is what happens whenever the "decide to act" step is degraded. The two loop guards stay
   in either way.

4. **The `claude` command line tool cannot expose a custom tool to Claude's built in tool
   feature without an API key.** So the Claude path writes the conversation out as text, asks
   for a `CALL` or `FINAL` line, and reads it. That is tool calling by hand instead of built
   in. Turned into a feature: it shows that built in tool features are just structured output
   plus a reader plus the same loop. The tutorial shows the built in version, about 15 lines,
   next to it.

## Design decisions

Each is a real choice, different from the obvious default.

1. **The demo tool is `get_weather`, not a calculator.** Most first agent tutorials use a
   calculator. That teaches the wrong lesson, that agents are for things the model is bad at,
   like arithmetic. Tools are for things the model cannot know or cannot do: live data,
   private data, actions with effects. Weather, which does not exist until you look it up,
   teaches that cleanly. It also forces the "should I call" question, because a model cannot
   fake current conditions, so a working model always calls and you can watch the mechanism.
   Cost: weather needs a fake (see below). A calculator would need nothing.

2. **`get_weather` is a fixed fake, not a real service.** A real API key plus a network call
   adds failure modes (rate limits, downtime, auth) that have nothing to do with agents. When
   the tutorial breaks, the reader should be debugging the loop, not a 401. A fixed fake also
   means the saved transcripts come out identical on the reader's machine. Cost: the forecast
   numbers are obviously fake. Fair price, and it makes the second failure vivid.

3. **The default model is Claude or `qwen2.5:3b`, not `llama3.2`.** Every other project in
   this portfolio uses `llama3.2` as the local model. This one cannot. The whole tutorial
   depends on the model deciding correctly whether to call the tool, and `llama3.2` cannot
   (see "What broke"). This is a real default changed because I ran the thing. Cost: one more
   model to download, and a break from the rest of the portfolio that needs this paragraph.

4. **Built in tool calling on the Ollama path, done by hand on the Claude path, on purpose.**
   The two paths reach the same loop by different routes, so the tutorial can show that
   "built in function calling" is a convenience layer over "ask for structured output, read
   it, loop." Cost: two code paths in `call_model` instead of one.

5. **What is left out on purpose:** several tools and choosing between them, running tools in
   parallel, chat history, managing the context window, retries and timeouts and streaming,
   permissions, structured output. Every one is a real production concern, and every one
   buries the single idea in a first tutorial. The tutorial has the full list with a one line
   reason each. Cost: this agent is a teaching toy, not a starting point for a product.

## Where not to trust it

- **This is a learning project, not a library.** No memory, no choosing between tools, no
  parallelism, no context management. Do not build a product on `agent.py`. Build it on
  understanding `agent.py`.
- **The Claude path does tool calling by hand,** so it depends on the model reliably
  producing the `CALL` or `FINAL` format. Claude does, which is why it is the default. A real
  system would use the built in tool feature (shown in the tutorial).
- **The one thing the tutorial cannot fully show is choosing between tools.** With a single
  tool there is no "which tool" decision, which is the hardest part of real agents. The
  exercise adds a second tool so you can watch that decision start to matter, and with
  `llama3.2`, fall apart.
- **`llama3.2`'s failures reproduce here but are not the full picture.** They show small
  model weakness at temperature 0 with this exact prompt and tool description. A different
  prompt or a tweak to the system prompt moves them.

Before betting anything on an agent design, run your real tool description against your
candidate model on 20 to 30 representative prompts and count how often it calls the right
tool with the right arguments. Do that before the framework, the evaluation work, or the
roadmap commitment.

## Try it yourself

```bash
pip install -r requirements.txt        # requests for the agent, matplotlib for the chart
```

**Default (Claude, no API key):** run `claude` once to log in, then:

```bash
python3 agent.py "What should I wear in Oslo today?"
python3 agent.py "Is it colder in Helsinki or Lisbon right now?"
```

**Local (Ollama):**

```bash
ollama pull qwen2.5:3b        # recommended
ollama pull llama3.2          # the "what broke" exhibit
python3 agent.py --backend ollama --model qwen2.5:3b "What's the capital of Japan?"
python3 agent.py --backend ollama --model llama3.2   "What is 17 times 4?"   # watch it break
```

**Regenerate everything:** `python3 demo.py` for the transcripts, `python3 make_chart.py` for
the chart.

**The exercise:** add a `get_time(timezone)` tool so the agent can answer *"what time is it
in Tokyo, and is it a reasonable hour to text someone there?"* It is written up step by step
in [TUTORIAL.md §10](TUTORIAL.md#10-try-it-yourself-add-a-second-tool).

## Takeaways

- The agent loop is about 40 lines and you should write it once by hand. The work that
  matters is everything the frameworks add around it: choosing between tools, managing
  context, retries, permissions, and the unglamorous part, measuring how reliably your model
  makes the call. A weak model turns "agent" into "random tool caller," and you only find
  that out by counting.
- "Add an agent" is not one decision. A single tool agent that only reads (like this one) is
  a weekend. An agent with several tools that can take actions needs tool choice, permission
  checks, and error recovery, and its reliability is capped by the model in a way more prompt
  tuning will not fix. Ask which one you are being quoted for.
- The short version: an agent is a language model in a loop that can ask your code to run
  functions and see the results before it answers. That is the whole thing. Every framework
  is wrapping that loop.

---

*Part of a portfolio of small, real projects. See the
[profile](https://github.com/ridhikagoel). I write these up in more depth in my newsletter,
AI Explained Better.*
