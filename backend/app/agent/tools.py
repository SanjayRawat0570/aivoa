"""The five LangGraph tools the FieldForce AI agent can call.

Each tool is a thin, well-documented wrapper over the shared service layer so
the agent operates on the same data paths as the REST API. A ``contextvar``
carries the active DB session and the currently-selected HCP into the tools,
because LangGraph invokes them as plain callables.
"""
from contextvars import ContextVar
from datetime import datetime, timedelta
from typing import Optional

from dateutil import parser as date_parser  # provided transitively; safe fallback below
from langchain_core.tools import tool

from .. import services

# Request-scoped context shared with the tools.
_db_ctx: ContextVar = ContextVar("db_ctx", default=None)
_hcp_ctx: ContextVar = ContextVar("hcp_ctx", default=None)
# Guards against the agent looping and logging the same interaction twice.
_logged_ctx: ContextVar = ContextVar("logged_ctx", default=None)


def set_context(db, hcp_id: Optional[int]):
    _db_ctx.set(db)
    _hcp_ctx.set(hcp_id)
    _logged_ctx.set(None)


def _db():
    db = _db_ctx.get()
    if db is None:
        raise RuntimeError("No DB session bound to agent context")
    return db


def _resolve_hcp(hcp_name: Optional[str], hcp_id: Optional[int]):
    """Resolve an HCP from an explicit id, a name, or the selected HCP.

    Falls back to the HCP currently selected in the UI when a name lookup
    fails, so the agent doesn't wrongly report "no HCP" while the rep clearly
    has one open.
    """
    db = _db()
    if hcp_id:
        hcp = services.get_hcp(db, hcp_id)
        if hcp:
            return hcp
    if hcp_name:
        hcp = services.find_hcp_by_name(db, hcp_name)
        if hcp:
            return hcp
    ctx_id = _hcp_ctx.get()
    if ctx_id:
        return services.get_hcp(db, ctx_id)
    return None


def _parse_date(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    val = value.strip().lower()
    if val in ("today",):
        return datetime.utcnow()
    if val in ("tomorrow",):
        return datetime.utcnow() + timedelta(days=1)
    if val in ("next week",):
        return datetime.utcnow() + timedelta(days=7)
    try:
        return date_parser.parse(value)
    except Exception:
        return None


# ------------------------------------------------------------------ TOOL 1
@tool
def log_interaction(
    interaction_type: str,
    notes: str,
    hcp_name: Optional[str] = None,
    channel: Optional[str] = None,
) -> str:
    """Log a NEW interaction with an HCP. Use this whenever the rep describes a
    meeting, call, visit or email they had with a doctor/HCP.

    The tool runs an LLM enrichment pipeline over the free-text `notes` to
    automatically produce a summary, sentiment, products discussed, key topics
    and follow-up flags — the rep only needs to describe what happened.

    Args:
        interaction_type: e.g. "Call", "Visit", "Email", "Meeting".
        notes: The rep's free-text description of the interaction.
        hcp_name: Name of the HCP (optional if an HCP is already selected).
        channel: e.g. "In-person", "Phone", "Video", "Email".
    """
    db = _db()
    # If the agent loops and calls this again in the same request, return the
    # already-logged result instead of creating a duplicate row.
    already = _logged_ctx.get()
    if already is not None:
        return already

    # Resolve the HCP; if a name is given but unknown, create the HCP so the
    # interaction can be logged immediately (mirrors the form's behaviour).
    hcp = _resolve_hcp(hcp_name, None)
    if not hcp and hcp_name:
        hcp = services.create_hcp(db, name=hcp_name.strip())
    if not hcp:
        return (
            "No HCP specified. Please tell me which HCP this interaction is with."
        )
    interaction = services.create_interaction(
        db,
        hcp_id=hcp.id,
        interaction_type=interaction_type,
        notes=notes,
        channel=channel,
        enrich=True,
        source="chat",
    )
    result = (
        f"Logged interaction #{interaction.id} with {hcp.name} "
        f"({interaction.interaction_type}). Summary: {interaction.summary} | "
        f"Sentiment: {interaction.sentiment} | "
        f"Products: {interaction.products_discussed or 'none'} | "
        f"Follow-up required: {interaction.follow_up_required}."
    )
    _logged_ctx.set(result)
    return result


# ------------------------------------------------------------------ TOOL 2
@tool
def edit_interaction(
    interaction_id: int,
    interaction_type: Optional[str] = None,
    channel: Optional[str] = None,
    notes: Optional[str] = None,
    summary: Optional[str] = None,
    sentiment: Optional[str] = None,
    re_enrich: bool = False,
) -> str:
    """Edit / correct an EXISTING logged interaction by its id.

    Use this when the rep wants to fix or update something already logged — for
    example changing the interaction type, correcting the notes, or overriding
    the sentiment. Set `re_enrich=True` to re-run the LLM extraction after the
    notes are updated.

    Args:
        interaction_id: The id of the interaction to modify.
        interaction_type: New interaction type, if changing.
        channel: New channel, if changing.
        notes: Replacement notes, if changing.
        summary: Manually overridden summary, if changing.
        sentiment: Manually overridden sentiment, if changing.
        re_enrich: Re-run LLM enrichment on the (new) notes.
    """
    db = _db()
    changes = {
        "interaction_type": interaction_type,
        "channel": channel,
        "notes": notes,
        "summary": summary,
        "sentiment": sentiment,
    }
    changes = {k: v for k, v in changes.items() if v is not None}
    updated = services.update_interaction(db, interaction_id, changes, re_enrich=re_enrich)
    if not updated:
        return f"No interaction found with id {interaction_id}."
    return (
        f"Updated interaction #{updated.id}. Type: {updated.interaction_type} | "
        f"Sentiment: {updated.sentiment} | Summary: {updated.summary}"
    )


# ------------------------------------------------------------------ TOOL 3
@tool
def get_interaction_history(
    hcp_name: Optional[str] = None,
    limit: int = 5,
) -> str:
    """Retrieve the recent interaction history for an HCP so the rep can
    prepare for a call or review past engagement. Returns the most recent
    interactions with their summaries and sentiment.

    Args:
        hcp_name: Name of the HCP (optional if one is selected).
        limit: How many recent interactions to return (default 5).
    """
    db = _db()
    hcp = _resolve_hcp(hcp_name, None)
    if not hcp:
        return "No matching HCP found."
    items = services.list_interactions(db, hcp_id=hcp.id, limit=limit)
    if not items:
        return f"No interactions logged yet for {hcp.name}."
    lines = [f"Recent interactions for {hcp.name}:"]
    for it in items:
        date = it.interaction_date.strftime("%Y-%m-%d") if it.interaction_date else "?"
        lines.append(
            f"  #{it.id} [{date}] {it.interaction_type} — "
            f"{it.summary or it.notes or ''} (sentiment: {it.sentiment})"
        )
    return "\n".join(lines)


# ------------------------------------------------------------------ TOOL 4
@tool
def schedule_follow_up(
    action: str,
    due_date: Optional[str] = None,
    hcp_name: Optional[str] = None,
) -> str:
    """Schedule a follow-up task/reminder for an HCP (e.g. "send dosing study",
    "book next visit"). Use this when the rep wants to plan a next step.

    Args:
        action: What needs to be done.
        due_date: When it is due — accepts "tomorrow", "next week" or a date
            like "2026-08-01".
        hcp_name: Name of the HCP (optional if one is selected).
    """
    db = _db()
    hcp = _resolve_hcp(hcp_name, None)
    if not hcp:
        return "No matching HCP found to attach the follow-up to."
    due = _parse_date(due_date)
    fu = services.create_followup(db, hcp_id=hcp.id, action=action, due_date=due)
    when = fu.due_date.strftime("%Y-%m-%d") if fu.due_date else "unspecified date"
    return f"Scheduled follow-up #{fu.id} for {hcp.name}: '{action}' (due {when})."


# ------------------------------------------------------------------ TOOL 5
@tool
def get_hcp_profile(
    hcp_name: Optional[str] = None,
) -> str:
    """Look up an HCP's profile and a quick engagement snapshot (specialty,
    institution, segment, number of interactions and latest sentiment) so the
    rep gets context and suggested next-best-action before engaging.

    Args:
        hcp_name: Name of the HCP (optional if one is selected).
    """
    db = _db()
    hcp = _resolve_hcp(hcp_name, None)
    if not hcp:
        return "No matching HCP found."
    interactions = services.list_interactions(db, hcp_id=hcp.id, limit=100)
    latest = interactions[0] if interactions else None
    open_followups = [
        f for f in services.list_followups(db, hcp_id=hcp.id) if f.status == "open"
    ]
    nba = "No prior interactions — introduce yourself and qualify interest."
    if latest and latest.follow_up_required and latest.follow_up_notes:
        nba = f"Address the open follow-up: {latest.follow_up_notes}"
    elif latest:
        nba = "Continue the relationship; reference the last discussion topics."
    return (
        f"HCP Profile — {hcp.name}\n"
        f"  Specialty: {hcp.specialty or 'n/a'} | Institution: {hcp.institution or 'n/a'}\n"
        f"  Segment: {hcp.segment or 'n/a'} | Total interactions: {len(interactions)}\n"
        f"  Latest sentiment: {latest.sentiment if latest else 'n/a'}\n"
        f"  Open follow-ups: {len(open_followups)}\n"
        f"  Suggested next best action: {nba}"
    )


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    get_interaction_history,
    schedule_follow_up,
    get_hcp_profile,
]
