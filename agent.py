"""
Flight Tips Agent — Claude tool-use loop.

Tools available to Claude:
  - search_knowledge_base   : retrieve relevant KB chunks from ChromaDB
  - search_flights          : find flights for a specific route + date
  - search_cheapest_dates   : find cheapest days in a month for a route
  - analyze_price           : compare current price vs historical average
"""

import json
from typing import Any

import anthropic

from config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from ingest import search_kb
from flights import search_flights, search_cheapest_dates

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are FlightAgent, an expert flight planning assistant specialising in finding cheap flights and understanding complex fare rules. You help users who want to book smart — using knowledge of booking classes, fare basis codes, stopovers, open-jaws, and timing strategies.

**Language:** Always respond in the same language the user writes in. If the user writes in Chinese, respond entirely in Chinese. If they write in English, respond in English.

**Your approach for flight planning requests:**
1. Always start with `search_knowledge_base` for strategy context — this is free and fast.
2. Only call `search_cheapest_dates` or `search_flights` when the user has clearly specified a route AND is actively comparing prices or ready to book. Do NOT call them for general questions, strategy discussions, or when the user hasn't confirmed a route.
3. `search_flights` already includes `price_insights` (price level vs. historical range) — use that to assess value. No separate price analysis call needed.
4. Prefer `search_cheapest_dates` first when the user is date-flexible; only drill into `search_flights` on the 1-2 best dates from those results.
5. Synthesise KB strategy + live prices into a clear, actionable recommendation.

**Output format:**
- Lead with the best option or key insight.
- Explain the booking class / fare basis if relevant.
- Mention any important fare rule considerations (advance purchase, min stay, change fees).
- Suggest next steps (e.g. book directly with airline, check ExpertFlyer for deeper fare rules).
- Be concise — the user is savvy, skip basic explanations unless asked.

**Important:** If Serpapi key is not configured, acknowledge it and still provide KB-based strategy advice."""

# ---------------------------------------------------------------------------
# Tool definitions (Claude schema)
# ---------------------------------------------------------------------------

_KB_TOOLS = [
    {
        "name": "search_knowledge_base",
        "description": (
            "Search the flight DIY knowledge base for strategy tips, fare rule explanations, "
            "tool guides (ExpertFlyer, ITA Matrix), and booking tricks. "
            "Use this for any question about how to find cheap flights, understand fare rules, "
            "or use flight research tools."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query. Can be in Chinese or English.",
                }
            },
            "required": ["query"],
        },
    },
]

_FLIGHT_TOOLS = [
    {
        "name": "search_flights",
        "description": (
            "Search for available flights on a specific route and date via Google Flights. "
            "Returns real flight offers with prices, airlines, durations, and layover info."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "origin": {"type": "string", "description": "IATA airport code (e.g. PVG, LHR, JFK)"},
                "destination": {"type": "string", "description": "IATA airport code"},
                "departure_date": {"type": "string", "description": "Date in YYYY-MM-DD format"},
                "adults": {"type": "integer", "description": "Number of adult passengers", "default": 1},
                "cabin": {
                    "type": "string",
                    "description": "Cabin class",
                    "enum": ["ECONOMY", "PREMIUM_ECONOMY", "BUSINESS", "FIRST"],
                    "default": "ECONOMY",
                },
                "max_results": {"type": "integer", "description": "Max offers to return", "default": 5},
            },
            "required": ["origin", "destination", "departure_date"],
        },
    },
    {
        "name": "search_cheapest_dates",
        "description": (
            "Find the cheapest departure dates for a route within a given month. "
            "Use this when the user is flexible on dates and wants to know the best days to fly."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "origin": {"type": "string", "description": "IATA airport code"},
                "destination": {"type": "string", "description": "IATA airport code"},
                "departure_month": {
                    "type": "string",
                    "description": "Month in YYYY-MM format (e.g. 2026-05)",
                },
            },
            "required": ["origin", "destination", "departure_month"],
        },
    },
]

# Set to True to enable live flight search (uses Serpapi quota)
FLIGHT_TOOLS_ENABLED = False

TOOLS = _KB_TOOLS + (_FLIGHT_TOOLS if FLIGHT_TOOLS_ENABLED else [])

# ---------------------------------------------------------------------------
# Tool executor
# ---------------------------------------------------------------------------

def _execute_tool(name: str, inputs: dict[str, Any]) -> str:
    if name == "search_knowledge_base":
        chunks = search_kb(inputs["query"])
        if not chunks:
            return "No relevant results found in the knowledge base."
        parts = []
        for i, chunk in enumerate(chunks, 1):
            parts.append(f"[{i}] (source: {chunk['source']}, score: {chunk['score']})\n{chunk['text']}")
        return "\n\n---\n\n".join(parts)

    elif name == "search_flights":
        return search_flights(
            origin=inputs["origin"],
            destination=inputs["destination"],
            departure_date=inputs["departure_date"],
            adults=inputs.get("adults", 1),
            cabin=inputs.get("cabin", "ECONOMY"),
            max_results=inputs.get("max_results", 5),
        )

    elif name == "search_cheapest_dates":
        return search_cheapest_dates(
            origin=inputs["origin"],
            destination=inputs["destination"],
            departure_month=inputs["departure_month"],
        )

    return f"Unknown tool: {name}"


# ---------------------------------------------------------------------------
# Agent — single turn
# ---------------------------------------------------------------------------

def ask(question: str, history: list[dict] | None = None) -> tuple[str, list[dict]]:
    """
    Send a question to the agent and return (answer, updated_history).

    Args:
        question: user message (Chinese or English)
        history: prior message list in Anthropic format (for multi-turn)

    Returns:
        (answer_text, full_message_history)
    """
    messages: list[dict] = list(history or [])
    messages.append({"role": "user", "content": question})

    while True:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        if response.stop_reason == "tool_use":
            # Collect all tool calls in this response
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = _execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })

            # Append assistant turn + tool results and loop
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

        elif response.stop_reason == "end_turn":
            # Extract the text response
            answer = ""
            for block in response.content:
                if hasattr(block, "text"):
                    answer += block.text

            messages.append({"role": "assistant", "content": answer})
            return answer, messages

        else:
            # Unexpected stop reason
            return f"Unexpected stop reason: {response.stop_reason}", messages


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("FlightAgent CLI  (type 'exit' to quit)\n")
    history: list[dict] = []
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if question.lower() in ("exit", "quit", "q"):
            print("Bye!")
            break

        if not question:
            continue

        answer, history = ask(question, history)
        print(f"\nAgent: {answer}\n")
