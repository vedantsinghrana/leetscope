"""Seeds `companies` and `company_topic_weights` from the curated static
dataset in data/companies_seed.json. Idempotent: safe to call on every
startup. This is reference data updated periodically by hand, never scraped
live -- see README.
"""

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app import models

DATA_DIR = Path(__file__).parent / "data"


def seed_companies(db: Session) -> None:
    with open(DATA_DIR / "companies_seed.json") as f:
        company_weights: dict[str, dict[str, float]] = json.load(f)

    for company_name, topic_weights in company_weights.items():
        company = db.query(models.Company).filter(models.Company.name == company_name).first()
        if company is None:
            company = models.Company(name=company_name)
            db.add(company)
            db.flush()

        existing = {
            row.topic_name: row
            for row in db.query(models.CompanyTopicWeight).filter(
                models.CompanyTopicWeight.company_id == company.id
            )
        }
        for topic_name, weight in topic_weights.items():
            if topic_name in existing:
                existing[topic_name].frequency_weight = weight
            else:
                db.add(
                    models.CompanyTopicWeight(
                        company_id=company.id, topic_name=topic_name, frequency_weight=weight
                    )
                )

    db.commit()
