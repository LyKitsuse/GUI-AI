"""Text conversation handling using the local Llama chat model.

This owns GUI-sama's personality and the tool-calling loop that lets the
model search the web and store memories on its own -- by calling real
OpenAI-style tools, instead of the old approach of asking the model to
hand-write a single blob of JSON (which needed a fragile string-repair
pass in bot.py to even parse reliably).

Requires a chat model that supports OpenAI-style tool/function calling in
LM Studio (most current Llama-3.1+ instruct builds do). If your loaded
model doesn't support tools, calls with tool_choice="auto" will just come
back with no tool_calls and a normal reply, so nothing breaks -- you just
won't get search/memory-via-tool-call until you switch models.
"""
import json
from datetime import datetime

import config
from core.llm_client import client
from memory import long_term
from tools.search import search_web

with open(config.PERSONALITY_PATH, "r", encoding="utf-8") as f:
    PERSONALITY = f.read()


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the web for current or unknown *external* "
                "information: news, prices, weather, sports results, or "
                "facts about the world that may have changed recently. "
                "Never use this for questions about who the user is, "
                "what server/channel this is, or anything about this "
                "conversation -- that's already given to you above, "
                "answer it directly instead."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query."}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remember",
            "description": (
                "Save a durable fact about the user for future "
                "conversations -- preferences, personal facts, ongoing "
                "projects. Do not use this for small talk or one-off "
                "questions."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "fact": {"type": "string"},
                    "importance": {
                        "type": "integer",
                        "description": "1-10, how important this is to remember.",
                    },
                },
                "required": ["fact"],
            },
        },
    },
]

MENTION_TOOL = {
    "type": "function",
    "function": {
        "name": "mention_user",
        "description": (
            "Get the exact Discord mention text for someone in this "
            "server who has opted in to being pinged. Only call this if "
            "you actually want to ping them by name -- then include the "
            "exact text this returns (like <@123456789>) verbatim in "
            "your reply. Never type out a mention yourself without "
            "calling this first."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Their username or display name."}
            },
            "required": ["name"],
        },
    },
}

MAX_TOOL_ROUNDS = 4


def _run_tool(name: str, args: dict, user_id: str, mentionable_users=None) -> str:
    if name == "web_search":
        return search_web(args.get("query", ""))

    if name == "remember":
        long_term.add_memory(
            user_id,
            "profile",
            args.get("fact", ""),
            args.get("importance", 5),
        )
        return "Saved."

    if name == "mention_user":
        query = args.get("name", "").strip().lower()
        if query:
            for uid, uname in mentionable_users or []:
                if query in uname.lower():
                    return f"<@{uid}>"
        return "No opted-in user found matching that name."

    return f"Unknown tool: {name}"


def _location_block(speaker: dict = None, location: dict = None) -> str:
    lines = []

    if location:
        lines.append(
            f"You're currently in the '{location['guild_name']}' Discord "
            f"server, in the #{location['channel_name']} channel."
        )
    else:
        lines.append("You're currently in a private DM -- just the two of you.")

    if speaker:
        lines.append(
            f"You're talking to {speaker['display_name']} (@{speaker['username']})."
        )

    return "\n".join(lines)


def _system_prompt(speaker: dict = None, location: dict = None, can_mention: bool = False) -> str:
    now = datetime.now()

    mention_line = (
        "\nYou can @ mention people who've opted in -- use the mention_user tool, "
        "don't guess at mention syntax yourself."
        if can_mention
        else ""
    )

    return f"""{PERSONALITY}

Current Date: {now.strftime('%A, %B %d, %Y')}
Current Time: {now.strftime('%I:%M %p')}
{_location_block(speaker, location)}

You already know who you're talking to and where, from the info above --
never use tools to figure out someone's identity or this conversation's
context, just answer directly.

You have tools for web search and memory. Use them only when they
genuinely apply -- most messages need no tool at all.{mention_line}

If a message is clearly sexual/NSFW, decline briefly and stay in
character. Don't use tools for it.

Reply with plain spoken dialogue only -- no JSON, no markdown fences,
no action tags.
"""


def ask(
    user_id: str,
    message: str,
    context: str = "",
    image_description: str = None,
    speaker: dict = None,
    location: dict = None,
    mentionable_users: list = None,
) -> str:
    """Run one full turn of chat, including any tool calls the model makes.

    speaker: {"display_name": ..., "username": ...} -- who's talking.
    location: {"guild_name": ..., "channel_name": ...} or None for a DM.
    mentionable_users: [(user_id, username), ...] -- opted-in users GUI is
        allowed to @ mention right now (empty/None disables the tool, e.g.
        in DMs where mentioning doesn't apply).

    Returns the final natural-language reply.
    """
    mentionable_users = mentionable_users or []

    user_message = message
    if image_description:
        user_message += f"\n\n[Attached image, as seen by your vision system]\n{image_description}"
    if context:
        user_message = f"{context}\n\nCurrent message:\n{user_message}"

    messages = [
        {
            "role": "system",
            "content": _system_prompt(speaker, location, can_mention=bool(mentionable_users)),
        },
        {"role": "user", "content": user_message},
    ]

    tools = TOOLS + ([MENTION_TOOL] if mentionable_users else [])

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=config.CHAT_MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=0.7,
        )

        choice = response.choices[0].message

        if not choice.tool_calls:
            return (choice.content or "").strip()

        messages.append(
            {
                "role": "assistant",
                "content": choice.content,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in choice.tool_calls
                ],
            }
        )

        for call in choice.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}

            result = _run_tool(call.function.name, args, user_id, mentionable_users)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": str(result),
                }
            )

    # Ran out of tool-call rounds without a final answer -- force a plain reply.
    final = client.chat.completions.create(
        model=config.CHAT_MODEL,
        messages=messages,
        temperature=0.7,
    )
    return (final.choices[0].message.content or "").strip()


def random_dm(user_id: str, username: str) -> str:
    """Generate a proactive, unprompted DM -- GUI reaching out first.

    No tools here on purpose: this is a one-shot "stray thought" message,
    not a response to something, so there's nothing to search/mention
    about. It does pull the user's top remembered facts (not
    relevance-filtered, since there's no current message to match against)
    to make it feel like she actually knows them.
    """
    memories = long_term.get_all_memories(user_id, limit=3)
    memory_block = ""
    if memories:
        memory_block = "\n\nThings you remember about them:\n" + "\n".join(
            f"- {content}" for content, _ in memories
        )

    now = datetime.now()

    system = f"""{PERSONALITY}

Current Date: {now.strftime('%A, %B %d, %Y')}
Current Time: {now.strftime('%I:%M %p')}

You're randomly popping into {username}'s DMs first, out of the blue, like
you just thought of them. Keep it short and casual -- a stray thought, a
question, a "hey remember when", whatever feels real. Don't explain that
you're reaching out randomly or that you're an AI. Don't open with a
customer-service "what's up" -- talk like a friend texting first.
{memory_block}

Reply with plain spoken dialogue only -- no JSON, no markdown fences,
no action tags.
"""

    response = client.chat.completions.create(
        model=config.CHAT_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": "(start the conversation)"},
        ],
        temperature=0.9,
    )

    return (response.choices[0].message.content or "").strip()
