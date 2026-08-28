"""
The agent's tools.

There is exactly ONE tool here, on purpose (see TUTORIAL.md -> "Design decisions").

A "tool" the model can call is really two things that have to agree with each other:

  1. a SPEC      - a JSON description of the tool that we send to the model. This is
                   all the model ever sees. It decides whether and how to call the
                   tool purely from this text.
  2. a FUNCTION  - the plain Python that actually runs when the model asks for the
                   tool. The model never sees this code; it only sees whatever the
                   function returns.

If the spec and the function drift apart (spec says the arg is "city", function
expects "location") the model will call the tool "correctly" per the spec and your
code will throw. Keeping them in sync is your job, not the framework's - because
there is no framework.
"""


def get_weather(city: str) -> dict:
    """
    MOCK weather lookup.

    Returns a deterministic fake forecast derived from the letters of the city
    name. It is fake so that every run of this tutorial produces the exact same
    transcript, and it takes no API key so anyone can run it.

    A real version would make an HTTP call to a weather API right here. That swap
    changes nothing about the agent loop in agent.py - which is the whole point of
    the tutorial. The loop does not care what a tool does internally, only that it
    takes JSON-ish arguments and returns something JSON-serialisable.
    """
    fingerprint = sum(ord(ch) for ch in city.strip().lower())
    temp_c = -5 + (fingerprint % 40)
    conditions = ["clear", "cloudy", "light rain", "heavy rain", "snow", "fog"][fingerprint % 6]
    return {"city": city, "temp_c": temp_c, "conditions": conditions}


# ---------------------------------------------------------------------------
# The spec the model reads. Note how much of "will the model call this at the
# right time" comes down to how well this description is written.
# ---------------------------------------------------------------------------
TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": (
                "Look up the current weather for a city. Returns the temperature "
                "in Celsius and a one-word conditions summary. Call this when the "
                "user asks about weather, temperature, or what to wear outside."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "The city to look up, e.g. 'Paris' or 'Oslo'.",
                    }
                },
                "required": ["city"],
            },
        },
    }
]

# The loop looks the function up here by the name the model used.
TOOL_FUNCTIONS = {
    "get_weather": get_weather,
}
