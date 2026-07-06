import os
import sys
import json
from sqlalchemy.orm import Session
from app.db.database import engine, get_db
from app.db.models import Base
from app.api.recruitment_routes import start_topcv_scrape

print("Initializing DB tables...")
Base.metadata.create_all(bind=engine)

print("Starting scrape test...")
db = next(get_db())
try:
    result = start_topcv_scrape(limit=1, db=db)
    print("\n--- SCRAPE AND PROCESS COMPLETED SUCCESSFULLY ---")
    print("Processed Data Sample:")
    print(json.dumps(result, indent=2, ensure_ascii=False))
except Exception as e:
    print(f"Error occurred: {e}")
