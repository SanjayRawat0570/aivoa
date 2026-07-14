"""Groq LLM helpers: a shared client + a structured enrichment pipeline.

The same enrichment routine is used by the structured form path and by the
LangGraph `log_interaction` tool, so both entry points produce identical,
consistently structured data.
"""
import json
from typing import Optional

from .config import get_settings

settings = get_settings()

# System prompt for the field-force assistant persona.
AGENT_SYSTEM_PROMPT = """You are "FieldForce AI", an assistant embedded in a \
pharmaceutical CRM used by field sales representatives who call on Healthcare \
Professionals (HCPs) such as doctors and pharmacists.

Your job is to help reps log, edit, retrieve and act on their HCP interactions.
You have tools available — use the appropriate tool to read or change data \
instead of guessing. When a rep describes a meeting or call in natural \
language, call `log_interaction` ONCE to persist it.

IMPORTANT rules to avoid loops:
- Call each tool at most ONCE per user message. Never call `log_interaction` \
more than once for the same interaction.
- Use only the tool(s) the user actually asked for. If they describe an \
interaction, just log it — do not also fetch the profile or history unless \
asked.
- As soon as the needed tool(s) have run, STOP calling tools and write a short \
final confirmation to the rep, quoting the interaction id.

Be concise, professional and compliant: never invent clinical claims and never \
give medical advice."""

ENRICH_PROMPT = """You extract structured CRM data from a pharma field rep's \
notes about a meeting with a Healthcare Professional (HCP).

Return ONLY a JSON object with exactly these keys:
- "summary": a crisp 1-2 sentence professional summary of the interaction.
- "sentiment": one of "Positive", "Neutral", "Negative" (the HCP's attitude).
- "products_discussed": array of product/brand names mentioned (may be empty).
- "key_topics": array of 2-5 short topic tags (may be empty).
- "follow_up_required": boolean.
- "follow_up_notes": short next-step description, or "" if none.

Do not include markdown fences. Notes:
---
{notes}
---"""


def _get_client():
    """Lazily build a ChatGroq client; returns None if not configured."""
    if not settings.llm_enabled:
        return None
    from langchain_groq import ChatGroq

    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=0.2,
    )


def _fallback_enrichment(notes: str) -> dict:
    """Deterministic enrichment used when no Groq key is configured, so the
    app is still fully demonstrable offline."""
    text = (notes or "").strip()
    lowered = text.lower()
    negative = any(w in lowered for w in ["not interested", "concern", "reject", "unhappy", "problem"])
    positive = any(w in lowered for w in ["interested", "great", "positive", "agreed", "keen", "excited"])
    sentiment = "Negative" if negative else "Positive" if positive else "Neutral"
    follow_up = any(w in lowered for w in ["follow up", "follow-up", "send", "schedule", "next", "sample"])
    summary = (text[:180] + "…") if len(text) > 180 else text
    return {
        "summary": summary or "Interaction logged.",
        "sentiment": sentiment,
        "products_discussed": [],
        "key_topics": [],
        "follow_up_required": follow_up,
        "follow_up_notes": "Follow up as noted." if follow_up else "",
    }


def enrich_notes(notes: str) -> dict:
    """Run the LLM extraction pipeline over rep notes and return a dict with
    summary / sentiment / products_discussed / key_topics / follow-up fields."""
    if not notes or not notes.strip():
        return {
            "summary": "",
            "sentiment": "Neutral",
            "products_discussed": [],
            "key_topics": [],
            "follow_up_required": False,
            "follow_up_notes": "",
        }

    client = _get_client()
    if client is None:
        return _fallback_enrichment(notes)

    try:
        resp = client.invoke(ENRICH_PROMPT.format(notes=notes))
        content = resp.content if hasattr(resp, "content") else str(resp)
        content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(content)
        # Normalise list fields to strings for storage.
        return {
            "summary": data.get("summary", ""),
            "sentiment": data.get("sentiment", "Neutral"),
            "products_discussed": data.get("products_discussed", []),
            "key_topics": data.get("key_topics", []),
            "follow_up_required": bool(data.get("follow_up_required", False)),
            "follow_up_notes": data.get("follow_up_notes", ""),
        }
    except Exception:
        # Never let enrichment failure block logging.
        return _fallback_enrichment(notes)


FORM_EXTRACT_PROMPT = """You are the assistant behind a pharma CRM "Log HCP \
Interaction" screen. A field rep describes an interaction in natural language. \
Extract the fields needed to auto-fill the structured form.

Return ONLY a JSON object with exactly these keys (use null / empty string \
when not mentioned, DO NOT invent facts):
- "is_interaction_log": boolean — true ONLY if the message describes a real \
  interaction/meeting/call to be logged (false for questions like "show me \
  history" or "what's the profile").
- "hcp_name": the HCP's name, e.g. "Dr. Smith" (null if none).
- "interaction_type": one of "Meeting", "Call", "Visit", "Email", "Conference" \
  (best guess, default "Meeting").
- "attendees": people present, or "" .
- "topics_discussed": concise summary of what was discussed.
- "materials_shared": brochures/materials shared, or "".
- "samples_distributed": samples given, or "".
- "sentiment": one of "Positive", "Neutral", "Negative".
- "outcomes": key outcomes/agreements, or "".
- "follow_up_actions": next steps/tasks, or "".
- "suggested_follow_ups": array of up to 3 short suggested next actions the rep \
  could take (e.g. "Schedule follow-up meeting in 2 weeks").

No markdown fences. Message:
---
{message}
---"""


def extract_form_fields(message: str) -> dict:
    """Extract structured Log-Interaction form fields from a chat message so the
    UI can auto-populate the left-hand form. Returns a dict; is_interaction_log
    is False when the message isn't describing a new interaction."""
    empty = {
        "is_interaction_log": False,
        "hcp_name": None,
        "interaction_type": "Meeting",
        "attendees": "",
        "topics_discussed": "",
        "materials_shared": "",
        "samples_distributed": "",
        "sentiment": "Neutral",
        "outcomes": "",
        "follow_up_actions": "",
        "suggested_follow_ups": [],
    }
    if not message or not message.strip():
        return empty

    client = _get_client()
    if client is None:
        # Offline heuristic fallback.
        e = _fallback_enrichment(message)
        empty.update(
            is_interaction_log=True,
            topics_discussed=e["summary"],
            sentiment=e["sentiment"],
            follow_up_actions=e["follow_up_notes"],
        )
        return empty

    try:
        resp = client.invoke(FORM_EXTRACT_PROMPT.format(message=message))
        content = resp.content if hasattr(resp, "content") else str(resp)
        content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(content)
        merged = {**empty, **{k: data.get(k, empty[k]) for k in empty}}
        return merged
    except Exception:
        return empty


def to_csv(value) -> Optional[str]:
    """Normalise a list/str into a comma-separated string for DB storage."""
    if value is None:
        return None
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)
