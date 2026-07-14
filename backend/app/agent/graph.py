"""LangGraph ReAct agent that orchestrates the five HCP sales tools.

Role of the agent
------------------
The agent is the conversational brain of the Log-Interaction screen's chat
mode. It interprets a rep's natural-language message, decides which of the five
tools to invoke (log, edit, retrieve history, schedule follow-up, profile),
executes them against the live database, and replies in plain language. This
lets a rep say "Just met Dr. Rao, discussed CardioX, she's keen — remind me to
send the trial data next week" and have the interaction logged, enriched by the
LLM, and a follow-up scheduled in one turn.
"""
from typing import List, Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from ..config import get_settings
from ..llm import AGENT_SYSTEM_PROMPT, extract_form_fields
from .tools import ALL_TOOLS, set_context

settings = get_settings()

# Built once and reused across requests.
_compiled_agent = None


def _build_agent():
    """Compile the LangGraph ReAct agent bound to Groq + the tool set."""
    from langchain_groq import ChatGroq
    from langgraph.prebuilt import create_react_agent

    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=0.1,
    )
    return create_react_agent(llm, ALL_TOOLS)


def _get_agent():
    global _compiled_agent
    if _compiled_agent is None:
        _compiled_agent = _build_agent()
    return _compiled_agent


def _to_lc_messages(history: List[dict], message: str):
    msgs = [SystemMessage(content=AGENT_SYSTEM_PROMPT)]
    for h in history:
        role = h.get("role")
        content = h.get("content", "")
        if role == "user":
            msgs.append(HumanMessage(content=content))
        elif role == "assistant":
            msgs.append(AIMessage(content=content))
    msgs.append(HumanMessage(content=message))
    return msgs


def run_agent(db, message: str, history: List[dict], hcp_id: Optional[int] = None) -> dict:
    """Run one agent turn. Returns {reply, tool_calls, llm_enabled}."""
    if not settings.llm_enabled:
        return {
            "reply": (
                "⚠️ The chat agent needs a Groq API key. Add GROQ_API_KEY to "
                "backend/.env to enable the LangGraph agent. You can still use "
                "the structured form to log interactions."
            ),
            "tool_calls": [],
            "llm_enabled": False,
            "form_patch": {},
            "suggested_follow_ups": [],
        }

    # Bind DB + selected HCP into the request-scoped context for the tools.
    set_context(db, hcp_id)

    agent = _get_agent()

    # Stream so we retain partial messages even if the model loops and hits the
    # recursion limit — that way a stuck agent degrades gracefully instead of
    # raising a 500.
    from langgraph.errors import GraphRecursionError

    messages = []
    api_error = None
    try:
        for chunk in agent.stream(
            {"messages": _to_lc_messages(history, message)},
            config={"recursion_limit": 12},
            stream_mode="values",
        ):
            messages = chunk.get("messages", messages)
    except GraphRecursionError:
        pass  # keep whatever messages/tool results we collected
    except Exception as exc:  # rate limits, transient API errors, etc.
        api_error = exc

    tool_calls = []
    pending = {}  # tool_call_id -> {tool, args}
    reply = ""

    for msg in messages:
        # Capture requested tool calls from AI messages.
        for tc in getattr(msg, "tool_calls", None) or []:
            pending[tc.get("id")] = {"tool": tc.get("name"), "args": tc.get("args", {})}
        # Capture tool results.
        if isinstance(msg, ToolMessage):
            info = pending.get(msg.tool_call_id, {"tool": msg.name, "args": {}})
            tool_calls.append(
                {
                    "tool": info["tool"],
                    "args": info["args"],
                    "result": str(msg.content),
                }
            )
        # Final assistant text.
        if isinstance(msg, AIMessage) and isinstance(msg.content, str) and msg.content.strip():
            reply = msg.content

    # If the model looped without producing a final text answer, synthesise a
    # concise reply from the tool results so the user still gets a response.
    if not reply.strip():
        if tool_calls:
            reply = tool_calls[-1].get("result") or "Done."
        elif api_error is not None:
            msg = str(api_error)
            if "rate_limit" in msg or "429" in msg:
                reply = (
                    "⚠️ Groq rate limit reached (free tier daily token cap). "
                    "Please wait a few minutes and try again."
                )
            else:
                reply = f"⚠️ The AI service returned an error: {msg[:160]}"
        else:
            reply = "Sorry, I couldn't complete that — please try rephrasing."

    # Extract structured fields from the rep's message to auto-fill the form.
    extracted = extract_form_fields(message)
    suggested = extracted.pop("suggested_follow_ups", []) or []
    form_patch = extracted if extracted.get("is_interaction_log") else {}

    return {
        "reply": reply,
        "tool_calls": tool_calls,
        "llm_enabled": True,
        "form_patch": form_patch,
        "suggested_follow_ups": suggested,
    }
