import pytest

from src.core.security import create_token, decode_token, hash_password, verify_password


def test_password_hash():
    hashed = hash_password("secure123")
    assert hashed != "secure123"
    assert verify_password("secure123", hashed)
    assert not verify_password("incorrect", hashed)


def test_token_roundtrip():
    assert decode_token(create_token(42)) == 42


def test_invalid_token():
    import jwt

    with pytest.raises(jwt.PyJWTError):
        decode_token("invalid")
