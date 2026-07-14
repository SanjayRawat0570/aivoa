"""Interaction endpoints powering the structured-form path of the screen."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import schemas, services
from ..database import get_db

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.get("", response_model=List[schemas.InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return services.list_interactions(db)


@router.post("", response_model=schemas.InteractionOut, status_code=201)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    hcp = services.resolve_or_create_hcp(db, hcp_id=payload.hcp_id, hcp_name=payload.hcp_name)
    if not hcp:
        raise HTTPException(400, "An HCP (hcp_id or hcp_name) is required")
    return services.create_interaction(
        db,
        hcp_id=hcp.id,
        interaction_type=payload.interaction_type,
        notes=payload.notes,
        channel=payload.channel,
        interaction_date=payload.interaction_date,
        interaction_time=payload.interaction_time,
        attendees=payload.attendees,
        topics_discussed=payload.topics_discussed,
        materials_shared=payload.materials_shared,
        samples_distributed=payload.samples_distributed,
        outcomes=payload.outcomes,
        follow_up_actions=payload.follow_up_actions,
        sentiment=payload.sentiment,
        enrich=payload.enrich,
        source=payload.source,
    )


@router.get("/{interaction_id}", response_model=schemas.InteractionOut)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    it = services.get_interaction(db, interaction_id)
    if not it:
        raise HTTPException(404, "Interaction not found")
    return it


@router.patch("/{interaction_id}", response_model=schemas.InteractionOut)
def update_interaction(
    interaction_id: int, payload: schemas.InteractionUpdate, db: Session = Depends(get_db)
):
    changes = payload.model_dump(exclude_unset=True, exclude={"re_enrich"})
    updated = services.update_interaction(
        db, interaction_id, changes, re_enrich=payload.re_enrich
    )
    if not updated:
        raise HTTPException(404, "Interaction not found")
    return updated


@router.delete("/{interaction_id}", status_code=204)
def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    if not services.delete_interaction(db, interaction_id):
        raise HTTPException(404, "Interaction not found")
