"""Business-logic layer shared by the REST API and the LangGraph tools.

Keeping this here (rather than in the routers) means the agent tools and the
HTTP endpoints operate on exactly the same code paths.
"""
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from . import models
from .llm import enrich_notes, to_csv


# ---------------- HCP ----------------
def list_hcps(db: Session) -> List[models.HCP]:
    return db.query(models.HCP).order_by(models.HCP.name).all()


def get_hcp(db: Session, hcp_id: int) -> Optional[models.HCP]:
    return db.query(models.HCP).filter(models.HCP.id == hcp_id).first()


_NAME_STOPWORDS = {"dr", "dr.", "prof", "prof.", "mr", "mr.", "ms", "ms.", "mrs", "mrs."}


def find_hcp_by_name(db: Session, name: str) -> Optional[models.HCP]:
    """Resolve an HCP by name, tolerant of partial names and titles.

    Handles cases like "Dr. Rao" matching "Dr. Anita Rao" (the middle name is
    skipped) by requiring every significant query token to appear in the name.
    """
    query = (name or "").strip()
    if not query:
        return None

    # 1) Fast path: direct substring match.
    hit = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{query}%")).first()
    if hit:
        return hit

    # 2) Token match: all non-title words in the query must be in the name.
    tokens = [t for t in query.lower().replace(".", " ").split() if t and t not in _NAME_STOPWORDS]
    if not tokens:
        return None
    for hcp in db.query(models.HCP).all():
        hay = hcp.name.lower()
        if all(tok in hay for tok in tokens):
            return hcp
    return None


def create_hcp(db: Session, **kwargs) -> models.HCP:
    hcp = models.HCP(**kwargs)
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


def resolve_or_create_hcp(db: Session, hcp_id=None, hcp_name=None) -> Optional[models.HCP]:
    """Return an HCP by id or name; if a name is given but not found, create it."""
    if hcp_id:
        hcp = get_hcp(db, hcp_id)
        if hcp:
            return hcp
    if hcp_name and hcp_name.strip():
        hcp = find_hcp_by_name(db, hcp_name)
        if hcp:
            return hcp
        return create_hcp(db, name=hcp_name.strip())
    return None


# ---------------- Interaction ----------------
def create_interaction(
    db: Session,
    hcp_id: int,
    interaction_type: str = "Meeting",
    notes: Optional[str] = None,
    channel: Optional[str] = None,
    interaction_date: Optional[datetime] = None,
    interaction_time: Optional[str] = None,
    attendees: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    materials_shared: Optional[str] = None,
    samples_distributed: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None,
    sentiment: Optional[str] = None,
    enrich: bool = True,
    source: str = "form",
) -> models.Interaction:
    """Create an interaction, optionally running the LLM enrichment pipeline.

    Enrichment source text = the raw notes if provided, else the topics field.
    """
    data = dict(
        hcp_id=hcp_id,
        interaction_type=interaction_type or "Meeting",
        channel=channel,
        interaction_date=interaction_date or datetime.utcnow(),
        interaction_time=interaction_time,
        attendees=attendees,
        topics_discussed=topics_discussed,
        materials_shared=materials_shared,
        samples_distributed=samples_distributed,
        outcomes=outcomes,
        follow_up_actions=follow_up_actions,
        sentiment=sentiment,
        notes=notes,
        source=source,
    )

    enrich_text = notes or topics_discussed
    if enrich and enrich_text:
        e = enrich_notes(enrich_text)
        data.update(
            summary=e["summary"],
            products_discussed=to_csv(e["products_discussed"]),
            key_topics=to_csv(e["key_topics"]),
            follow_up_required=e["follow_up_required"],
            follow_up_notes=e["follow_up_notes"],
        )
        # Only infer sentiment if the caller didn't set one explicitly.
        if not sentiment:
            data["sentiment"] = e["sentiment"]

    interaction = models.Interaction(**data)
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def get_interaction(db: Session, interaction_id: int) -> Optional[models.Interaction]:
    return (
        db.query(models.Interaction)
        .filter(models.Interaction.id == interaction_id)
        .first()
    )


def list_interactions(
    db: Session, hcp_id: Optional[int] = None, limit: int = 50
) -> List[models.Interaction]:
    q = db.query(models.Interaction)
    if hcp_id:
        q = q.filter(models.Interaction.hcp_id == hcp_id)
    return q.order_by(models.Interaction.interaction_date.desc()).limit(limit).all()


def update_interaction(
    db: Session, interaction_id: int, changes: dict, re_enrich: bool = False
) -> Optional[models.Interaction]:
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return None

    for field, value in changes.items():
        if value is not None and hasattr(interaction, field):
            setattr(interaction, field, value)

    # If the notes changed and re-enrichment is requested, re-run the LLM.
    if re_enrich and interaction.notes:
        e = enrich_notes(interaction.notes)
        interaction.summary = e["summary"]
        interaction.sentiment = e["sentiment"]
        interaction.products_discussed = to_csv(e["products_discussed"])
        interaction.key_topics = to_csv(e["key_topics"])
        interaction.follow_up_required = e["follow_up_required"]
        interaction.follow_up_notes = e["follow_up_notes"]

    db.commit()
    db.refresh(interaction)
    return interaction


def delete_interaction(db: Session, interaction_id: int) -> bool:
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return False
    db.delete(interaction)
    db.commit()
    return True


# ---------------- Follow-up ----------------
def create_followup(
    db: Session,
    hcp_id: int,
    action: str,
    due_date: Optional[datetime] = None,
    interaction_id: Optional[int] = None,
) -> models.FollowUp:
    fu = models.FollowUp(
        hcp_id=hcp_id,
        action=action,
        due_date=due_date,
        interaction_id=interaction_id,
    )
    db.add(fu)
    db.commit()
    db.refresh(fu)
    return fu


def list_followups(db: Session, hcp_id: Optional[int] = None) -> List[models.FollowUp]:
    q = db.query(models.FollowUp)
    if hcp_id:
        q = q.filter(models.FollowUp.hcp_id == hcp_id)
    return q.order_by(models.FollowUp.created_at.desc()).all()
