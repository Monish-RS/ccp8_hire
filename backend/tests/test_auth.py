import pytest
from app.auth import hash_password, verify_password, create_access_token
from jose import jwt
from app.config import settings

def test_password_hashing():
    raw_pass = "secure_password_123"
    hashed = hash_password(raw_pass)
    assert hashed != raw_pass
    assert verify_password(raw_pass, hashed)
    assert not verify_password("wrong_pass", hashed)

def test_jwt_token_creation_and_decoding():
    data = {"sub": "test@example.com"}
    token = create_access_token(data)
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    assert decoded["sub"] == "test@example.com"
