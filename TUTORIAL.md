# Build your first AI agent (no framework, ~35 lines)

*A walkthrough for someone who has used ChatGPT but never built an "agent." No prior
agent-building knowledge assumed. Every code block is explained.*

By the end you will be able to point at a diagram of LangChain / the OpenAI Agents SDK /
Claude's tool use and say "I know what that loop is doing, because I wrote it."

---

## 1. What problem does an "agent" solve?

A plain language model call is a function: text in, text out. It has two hard limits.

1. **It only knows what was in its training data.** Ask it today's weather, your company's
   Q3 numbers, or whether a server is up, and it will either refuse or guess.
2. **It can't *do* anything.** It can write the email but not send it; describe the API call
   but not make it.

An **agent** is the pattern that fixes both. You give the model a list of **tools** —
functions it's allowed to ask you to run — and you put the model call inside a **loop**. Each
time around, the model either asks for a tool or gives a final answer. When it asks for a
tool, your code runs the real function and hands the result back. The loop repeats until the
model stops asking.

That's it. There is no other magic. The rest of this tutorial is making that sentence
concrete.

---

## 2. What a "tool" actually is

A tool is **two things that have to agree**:

| | What it is | Who sees it |
|---|---|---|
| **The spec** | A JSON description of the function: its name, what it does, its arguments | The model. This is *all* the model sees. |
| **The function** | Ordinary code that runs when the model asks for the tool | Your program. The model never sees the code, only what it returns. |

Here is the one tool in this project ([`tools.py`](tools.py)):

```python
def get_weather(city: str) -> dict:
    # MOCK: a deterministic fake forecast derived from the letters of the city name,
    # so every run of this tutorial produces the same transcript, with no API key.
    fingerprint = sum(ord(ch) for ch in city.strip().lower())
    temp_c = -5 + (fingerprint % 40)
    conditions = ["clear", "cloudy", "light rain", "heavy rain", "snow", "fog"][fingerprint % 6]
    return {"city": city, "temp_c": temp_c, "conditions": conditions}
```

And the spec the model reads:

```python
TOOL_SPECS = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": ("Look up the current weather for a city. Returns the temperature "
                        "in Celsius and a one-word conditions summary. Call this when the "
                        "user asks about weather, temperature, or what to wear outside."),
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string",
                                    "description": "The city to look up, e.g. 'Paris' or 'Oslo'."}},
            "required": ["city"],
        },
    },
}]
```

Notice how much of "will the model call this at the right moment" is just **how well that
`description` is written.** The spec is a prompt. It is the only thing standing between the
model and a wrong decision. (Section 7 shows a model that gets this wrong constantly.)

> **The tool is a mock on purpose.** A real `get_weather` would make an HTTP request to a
> weather API right here. That swap changes *nothing* about the loop below — which is the
> whole point. See [Design decisions](#9-design-decisions-what-i-changed-and-why).

---

## 3. What a "tool call" is at the API level

When you send a model a message *and* a list of tool specs, the reply comes back in one of
two shapes.

**Shape A — a normal answer:**

```json
{ "role": "assistant", "content": "Tokyo is the capital of Japan." }
```

**Shape B — a request to call a tool:**

```json
{
  "role": "assistant",
  "content": "",
  "tool_calls": [
    { "function": { "name": "get_weather", "arguments": { "city": "Oslo" } } }
  ]
}
```

A "tool call" is **just shape B**. The model does not run anything. It cannot. It emits a
piece of JSON that says *"I would like `get_weather` to be run with `city='Oslo'`, please give
me the result."* Your code decides whether to honor that, runs the actual Python function,
and appends the return value to the conversation as a new message with `role: "tool"`. Then
you call the model again.

Native "tool calling" / "function calling" APIs (OpenAI, Anthropic, Ollama) give you shape B
as structured data. If a model doesn't support it, you can get the same effect by asking for
JSON in the prompt and parsing it yourself — which is exactly what this project's Claude
backend does (section 8). **Native tool calling is a convenience layer over "ask for
structured output, parse it, loop."** Nothing more.

---

## 4. Why there has to be a loop

Because one model call isn't enough to finish the job:

- Call 1: the model sees your question and the tools. It decides it needs the weather. It
  emits a tool call. **It does not have an answer yet.**
- Your code runs `get_weather` and appends the result.
- Call 2: the model now sees the weather data and writes the actual answer.

Two model calls, one tool run, for one user question. A harder question ("compare five
cities") might be six calls. You don't know in advance how many it takes, so you loop until
the model signals it's done — by replying with shape A instead of shape B.

---

## 5. The loop, in full

This is the entire agent ([`agent.py`](agent.py), lightly trimmed):

```python
def run_agent(user_message, backend="claude", model=None):
    # The conversation is just a list. The loop only ever appends to it.
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    for step in range(MAX_STEPS):                       # a cap, so a confused model can't loop forever
        message = call_model(messages, backend, model)  # <-- the ONLY line that touches a model
        messages.append(message)                        # remember what it said, verbatim

        tool_calls = message.get("tool_calls")
        if not tool_calls:
            return message.get("content", ""), messages # shape A -> this is the answer. Done.

        # shape B: run each requested tool, append the result, loop again
        for call in tool_calls:
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            fn = TOOL_FUNCTIONS.get(name)
            if fn is None:
                result = {"error": f"No tool named '{name}'."}   # model asked for a tool that doesn't exist
            else:
                try:
                    result = fn(**args)
                except Exception as exc:
                    result = {"error": f"{type(exc).__name__}: {exc}"}  # model sent bad arguments
            messages.append({"role": "tool", "name": name, "content": json.dumps(result)})

    return "[agent stopped: hit MAX_STEPS]", messages
```

Read the comments. The loop is doing four things:

1. **Keep a list of messages.** That list *is* the agent's entire memory. There is no
   database, no hidden state.
2. **Call the model with the whole list every time.** Models are stateless — they don't
   remember the last call, so you re-send everything. (This is also why long agent runs get
   expensive: the list keeps growing and you pay for it on every turn.)
3. **If the model asked for tools, run them and append the results.** Note the two guards:
   an unknown tool name returns an error instead of crashing, and a tool that throws (bad
   arguments) returns an error instead of crashing. Both happen with real models.
4. **Stop when the model answers with text**, or when you hit `MAX_STEPS`.

Everything else in `agent.py` is `call_model` (section 8) and console printing.

---

## 6. A real run, message by message

`python3 agent.py "What should I wear in Oslo today?"` — full transcript in
[`transcripts/01_wear_oslo.md`](transcripts/01_wear_oslo.md). Here is what lands in
`messages`:

| # | role | content |
|---|---|---|
| 0 | `system` | *You are a helpful assistant. You can call the get_weather tool when…* |
| 1 | `user` | `What should I wear in Oslo today?` |
| 2 | `assistant` | *(shape B)* `tool_calls: [get_weather({"city": "Oslo"})]` |
| 3 | `tool` | `{"city": "Oslo", "temp_c": 0, "conditions": "cloudy"}` |
| 4 | `assistant` | *(shape A)* "It's 0°C and cloudy in Oslo today, so dress warmly: a heavy winter coat, hat, gloves, and scarf. Layering is a good idea…" |

**Step 0:** the model got messages `[0, 1]`. It can't know Oslo's weather, so it emitted a
tool call (message 2). The loop saw `tool_calls`, ran `get_weather("Oslo")`, and appended the
real return value (message 3).

**Step 1:** the model got messages `[0, 1, 2, 3]` — now including the weather. It had
everything it needed, so it replied with plain text (message 4). No `tool_calls`, so the loop
returned it and stopped.

Five messages. Two model calls. One tool run. That's a complete agent execution.

![the messages array growing](outputs/message_array.png)

### Two tools in one task

`"Is it colder in Helsinki or Lisbon right now?"`
([`transcripts/02_helsinki_lisbon.md`](transcripts/02_helsinki_lisbon.md)) — the model asks
for **both** cities in step 0 (`tool_calls` can hold more than one), the loop runs both,
appends both results, and the model compares them in step 1. The mock says Lisbon is 2°C and
Helsinki 10°C, so the agent reports Lisbon is colder — **it trusts whatever the tool
returned**, even though that's counter-intuitive. An agent is only as good as its tools.

### No tool needed

`"What's the capital of Japan?"`
([`transcripts/03_capital_japan.md`](transcripts/03_capital_japan.md)) — three messages.
The model answered from its own knowledge in step 0 and the loop stopped immediately.
**Being offered a tool is not being told to use it.** (Unless you're using a small model —
section 7.)

---

## 7. What broke: getting the model to *decide* correctly is the hard part

The loop took an afternoon. Getting a small local model to reliably decide *whether to call
the tool* took longer than everything else combined, and I never fully won.

Every other project in this portfolio uses `llama3.2` (3B) as the local model. Here is
`llama3.2` running the exact same agent:

| Prompt | What it did | Transcript |
|---|---|---|
| "What's the capital of Japan?" | Called `get_weather("Tokyo")` for no reason, *then* answered "Tokyo" correctly anyway | [04](transcripts/04_llama32_overcalls_factual.md) |
| "Write me a one-line haiku about coffee." | Called `get_weather("coffee")` — passing a *drink* as a city — got back "snow", and wrote a haiku about snow: *"Frosted coffee cup / Snowflakes gently falling slow…"* | [05](transcripts/05_llama32_corrupts_output.md) |
| "What is 17 times 4?" | Printed `{"name": "Math", "parameters": {"city": "17", "op": "*", "b": "4"}}` **as its answer** — a made-up tool call, as plain text, never using the real tool channel | [06](transcripts/06_llama32_fake_tool_call.md) |

Three distinct failure modes:

1. **Over-calling** (04): the model treats "a tool exists" as "I must use it." Usually
   harmless here because the model ignores the junk result — but you're still paying latency
   and tokens for a pointless round trip.
2. **Context contamination** (05): once a spurious tool result is in `messages`, the model
   *can't ignore it.* The snow leaked into a poem about coffee. In a real agent this is how
   you get an answer confidently built on irrelevant retrieved data.
3. **Faking the format** (06): the model doesn't emit a real `tool_calls` object at all — it
   writes something that *looks* like a tool call into the text field. Our loop sees no
   `tool_calls`, treats the JSON as the final answer, and the user gets garbage. Note it even
   reused `"city"` as an argument name, bleeding the weather schema into a math "tool" that
   doesn't exist.

**The fix was to change the default model, not the code.** `qwen2.5:3b` — same size class,
same speed, also free and local — handles all three prompts correctly. And the `claude`
backend (the real default) never gets these wrong. The loop's two error guards (unknown tool
name, tool throws) stay in regardless, because *any* model will occasionally send a malformed
call and "crash the agent" is never the right response to that.

**The lesson for a PM:** the demo where an agent works is easy. The reliability of the
decide-whether-to-act step is the entire ballgame, and it's very sensitive to model quality.
"We'll just use a small open model to keep costs down" is a decision that needs to be tested
on *your* tool-calling, not assumed.

---

## 8. Using a different model

`call_model` is the only function that talks to a model. Everything else is model-agnostic.
This project ships two backends:

**`--backend ollama`** uses native tool calling — you hand Ollama the `TOOL_SPECS` and it
returns a structured `tool_calls` array. No parsing on your side:

```python
resp = requests.post("http://localhost:11434/api/chat", json={
    "model": model, "messages": messages, "tools": TOOL_SPECS,
    "stream": False, "options": {"temperature": 0},
})
return resp.json()["message"]
```

**`--backend claude`** (the default) can't reach Claude's native tool API without an API
key, so it does tool calling the manual way: it serializes `messages` to text, asks the
`claude` CLI to reply with `CALL <tool> {json}` or `FINAL <answer>`, and **parses that back
into the same shape** the Ollama path returns. The loop upstream can't tell the difference.
This is the clearest possible demonstration that native tool calling is just structured
output + a parser.

**The hosted-API version** (not run here — no API key) is about 15 lines. With the Anthropic
SDK, using its *native* tool use:

```python
import anthropic
client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY

# Anthropic's tool schema calls the arg block `input_schema`; ours calls it
# `parameters`. Same JSON Schema inside - just a rename.
ANTHROPIC_TOOLS = [{"name": s["function"]["name"],
                    "description": s["function"]["description"],
                    "input_schema": s["function"]["parameters"]} for s in TOOL_SPECS]

def call_model(messages, *_):
    resp = client.messages.create(
        model="claude-opus-5", max_tokens=1024,
        thinking={"type": "adaptive"},        # leave thinking ON - see note below
        tools=ANTHROPIC_TOOLS, messages=messages,
    )
    tool_calls = [{"function": {"name": b.name, "arguments": b.input}}
                  for b in resp.content if b.type == "tool_use"]
    text = "".join(b.text for b in resp.content if b.type == "text")
    return {"role": "assistant", "content": text, "tool_calls": tool_calls or None}
```

Same input, same output shape, same loop. That is what every agent framework is wrapping.

> **Even a frontier model has failure mode #3 (section 7) if you misconfigure it.**
> Anthropic's own docs warn that running Claude Opus 5 with `thinking: {"type": "disabled"}`
> makes it *"occasionally write a tool call into its visible text instead of a tool_use
> block: the turn succeeds, the call never runs, no error is raised, and in an agentic loop
> that text pollutes later turns."* That is exactly what `llama3.2` did with `17 times 4`.
> Keeping thinking on is the fix. The failure isn't unique to small models — it's what
> happens whenever the model's "decide to act" step is degraded.

---

## 9. Design decisions (what I changed, and why)

The portfolio rule for this workspace: change at least one real decision from whatever an AI
would default to, and write down why.

### The tool is `get_weather`, not a calculator

Most "first agent" tutorials use a calculator (`add`, `multiply`). I deliberately didn't:

- A calculator invites the wrong mental model — *"agents are for things the LLM is bad at,
  like math."* That's not the point. Tools are for things the model **cannot know or cannot
  do**: live data, private data, actions with side effects. Weather — information that
  doesn't exist until you look it up — teaches that cleanly.
- A calculator makes the decision-to-call ambiguous. Models will happily do `17 * 4` in
  their head and skip the tool, so your demo becomes "sometimes it calls, sometimes it
  doesn't, and both look fine." Weather forces the issue: the model *cannot* fake current
  conditions, so a correct model always calls, and you can actually see the mechanism work.
- Weather needs a **parameter extracted from natural language** ("what's it like in Oslo?"
  → `city="Oslo"`). Parameter extraction is the part beginners miss, and a zero-argument or
  fixed-argument tool hides it.

### `get_weather` is a mock, not a real API

The obvious "make it real" move is to call a live weather API. I didn't, and I'd make the
same call again for a *first* tutorial:

- A real API key + network call adds a failure mode (rate limits, downtime, auth) that has
  nothing to do with agents. When the tutorial breaks, the reader should be debugging the
  loop, not a 401.
- A mock that's **deterministic** (seeded by the city name) means the transcripts in this
  repo reproduce exactly on your machine. You can follow along and get the same numbers.
- Swapping in a real API is a 3-line change to one function and *provably* doesn't touch the
  loop — which is a better lesson than making it real from the start would have been.

The cost: the numbers are obviously fake (0°C and cloudy in Oslo; "snow" for a city called
"coffee"). That's a fair price, and the "coffee → snow" absurdity actually makes failure
mode #2 in section 7 impossible to miss.

### The default model is `qwen2.5:3b` / `claude`, not `llama3.2`

Covered in section 7. Short version: the whole tutorial hinges on the model deciding
correctly whether to call the tool, and `llama3.2:3b` can't. This is a real decision changed
from the portfolio default, forced by actually running the thing.

### What I deliberately left out

A production agent has all of this. A first tutorial should have none of it, because each one
buries the single idea:

| Left out | Why it's fine to skip here |
|---|---|
| **Multiple tools + tool selection** | One tool shows the mechanism. Ten tools is a retrieval problem *on top of* the mechanism. |
| **Parallel tool execution** | The loop runs tool calls in a plain `for` loop. Fine for a demo; a real one runs them concurrently. |
| **Conversation memory / multi-turn chat** | The agent handles one user message and exits. Adding chat history is "append to the same list", nothing new. |
| **Token-budget / context-window management** | Real agents summarize or trim `messages` when it gets long. Here it never does. |
| **Retries, timeouts, streaming** | Production concerns, zero teaching value for "what is an agent." |
| **Guardrails / output validation / permissions** | A real agent that can *act* needs "are you sure?" gates. Ours only reads a mock, so the stakes are zero — which is the right place to start. |
| **Structured final output** | The agent returns a string. A real one often needs typed JSON out. |

If you can build and explain the loop in section 5, every item in that table is an
incremental addition you can now reason about — not a mystery inside a framework.

---

## 10. Try it yourself: add a second tool

The exercise that turns this from read-only to hands-on. Add a `get_time(timezone)` tool so
the agent can answer *"what time is it in Tokyo, and should I text my colleague there now?"*

**1. Write the function** in [`tools.py`](tools.py):

```python
from datetime import datetime
from zoneinfo import ZoneInfo

def get_time(timezone: str) -> dict:
    now = datetime.now(ZoneInfo(timezone))          # timezone like "Asia/Tokyo"
    return {"timezone": timezone, "time": now.strftime("%H:%M"), "weekday": now.strftime("%A")}
```

**2. Add its spec** to `TOOL_SPECS` — copy the `get_weather` block, change the name,
description, and the one parameter to `timezone`. **Get the description right**: it's the
only thing telling the model when to reach for this instead of `get_weather`.

**3. Register it** so the loop can find it by name:

```python
TOOL_FUNCTIONS = {"get_weather": get_weather, "get_time": get_time}
```

**4. Run it:**

```bash
python3 agent.py "What time is it in Tokyo right now?"
python3 agent.py "Is it a reasonable hour to call someone in Los Angeles, and what's the weather there?"
```

The second prompt should make the agent call **both** tools. Watch the trace: you'll see it
pick `get_time` for the "reasonable hour" part and `get_weather` for the weather part, in
whatever order it decides. You just built a two-tool agent, and the loop didn't change at
all.

**Bonus:** now run that same two-tool setup with `--backend ollama --model llama3.2` and
watch tool *selection* fall apart. That's section 7, live.

---

## 11. Where to go next

- **Read [`agent.py`](agent.py) top to bottom.** It's ~240 lines, and more than half of that
  is comments and the two model adapters. You now know what all of it does.
- **Read one framework's agent loop** — the [OpenAI Agents SDK](https://github.com/openai/openai-agents-python)
  `Runner.run`, or LangGraph's `create_react_agent`. You'll recognize the `for` loop, the
  `messages` list, the tool dispatch. The framework adds parallelism, retries, tracing,
  memory, and a tool registry — all the stuff in the section 9 table.
- **The sibling project** [`rag-from-scratch-pm-guide`](../rag-from-scratch-pm-guide) does
  the same "build the primitive, then you understand the framework" move for retrieval.

---

*Part of a portfolio of small, real AI projects — see the
[profile](https://github.com/ridhikagoel). I write these up in more depth in my newsletter,
**AI Explained Better**.*
