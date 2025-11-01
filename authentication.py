from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHash
from fastapi import HTTPException, status
from config import config
from dotenv import load_dotenv
from jose import jwt
from app.models import *

_ph = PasswordHasher()

def get_password_hash(password: str) -> str:

    # Returns an argon2id hash string for the given password.

    if not isinstance(password, str):
        raise TypeError("password must be a string")
    return _ph.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    
    # Verify a plaintext password against an argon2 hash.
    # Returns True if it matches, False otherwise.
    if not isinstance(plain_password, str):
        raise TypeError("plain_password must be a string")
    if not isinstance(hashed_password, str):
        raise TypeError("hashed_password must be a string")
    try:
        return _ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHash):
        return False

async def very_token(token: str):
    try:
        payload = jwt.decode(token, config["SECRET"], algorithms=["HS256"])
        user = await User.get(id=payload["id"])

    except:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    return user