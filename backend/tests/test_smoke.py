def test_import_app():
    # Ensures the FastAPI app and models import cleanly.
    from app.main import app
    assert app.title == "ADEL WARZONE INTELLIGENCE"


def test_models_import():
    from app.models import Weapon, User, AuditLog, MetaRanking
    assert Weapon.__tablename__ == "weapons"
    assert User.__tablename__ == "users"
    assert AuditLog.__tablename__ == "audit_logs"
    assert MetaRanking.__tablename__ == "meta_rankings"
