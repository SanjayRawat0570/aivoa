"""Seed a few sample HCPs so the UI has data on first run."""
from .database import SessionLocal
from . import models, services


SAMPLE_HCPS = [
    dict(name="Dr. Anita Rao", specialty="Cardiology", institution="Apollo Hospital",
         email="anita.rao@example.com", segment="High prescriber"),
    dict(name="Dr. Vivek Menon", specialty="Endocrinology", institution="Fortis Clinic",
         email="vivek.menon@example.com", segment="Medium prescriber"),
    dict(name="Dr. Sarah Lin", specialty="Oncology", institution="City Cancer Center",
         email="sarah.lin@example.com", segment="Key opinion leader"),
]


def seed_if_empty():
    db = SessionLocal()
    try:
        if db.query(models.HCP).count() == 0:
            for h in SAMPLE_HCPS:
                services.create_hcp(db, **h)
    finally:
        db.close()
