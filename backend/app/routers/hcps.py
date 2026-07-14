"""HCP CRUD + interaction history endpoints."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import schemas, services
from ..database import get_db

router = APIRouter(prefix="/api/hcps", tags=["hcps"])


@router.get("", response_model=List[schemas.HCPOut])
def list_hcps(db: Session = Depends(get_db)):
    return services.list_hcps(db)


@router.post("", response_model=schemas.HCPOut, status_code=201)
def create_hcp(payload: schemas.HCPCreate, db: Session = Depends(get_db)):
    return services.create_hcp(db, **payload.model_dump())


@router.get("/{hcp_id}", response_model=schemas.HCPOut)
def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    hcp = services.get_hcp(db, hcp_id)
    if not hcp:
        raise HTTPException(404, "HCP not found")
    return hcp


@router.get("/{hcp_id}/interactions", response_model=List[schemas.InteractionOut])
def hcp_interactions(hcp_id: int, db: Session = Depends(get_db)):
    return services.list_interactions(db, hcp_id=hcp_id)


@router.get("/{hcp_id}/followups", response_model=List[schemas.FollowUpOut])
def hcp_followups(hcp_id: int, db: Session = Depends(get_db)):
    return services.list_followups(db, hcp_id=hcp_id)
