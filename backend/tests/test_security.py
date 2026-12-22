from app.core.security import hash_password, verify_password, validate_password_strength, hash_token, generate_session_token


def test_password_hash_and_verify():
    pw = "StrongPass123"
    h = hash_password(pw)
    assert h != pw
    assert verify_password(pw, h) is True
    assert verify_password("wrong", h) is False


def test_password_strength():
    assert validate_password_strength("short") is not None
    assert validate_password_strength("alllowercase1") is not None
    assert validate_password_strength("NoNumberHere") is not None
    assert validate_password_strength("GoodPass123") is None


def test_token_hashing():
    t = generate_session_token()
    assert len(t) > 20
    assert hash_token(t) == hash_token(t)
    assert hash_token(t) != hash_token(generate_session_token())
