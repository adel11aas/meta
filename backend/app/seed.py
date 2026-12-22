"""Standalone seed runner.
Usage:
  python -m app.seed
"""
from app.database.session import SessionLocal, engine, Base
from app.main import seed_defaults


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_defaults(db)
        print("Seed completed.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
