from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)


def test_password_hash_roundtrip() -> None:
    password_hash = hash_password("correct horse battery staple")

    assert password_hash != "correct horse battery staple"
    assert verify_password("correct horse battery staple", password_hash)
    assert not verify_password("wrong password", password_hash)


def test_session_token_is_random_and_hashed() -> None:
    first = generate_session_token()
    second = generate_session_token()

    assert first != second
    assert hash_session_token(first) != first
    assert hash_session_token(first) == hash_session_token(first)
