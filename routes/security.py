from database import get_env
from fastapi import APIRouter, HTTPException , Depends, Header
import jwt
import bcrypt
from datetime import datetime , timezone , timedelta
SECRET_KEY=get_env("SECRET_KEY")
ALGORITHM="HS256"
ISSUER = "inventory"

def create_access_token(user_id: int, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
        "iss": ISSUER,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
 

def get_current_user(authorization: str | None = Header(default=None)) -> int:
    if authorization is None  : 
        raise HTTPException(status_code=401 , detail = "invalid header")
    elif not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401 , detail="missing token")
    else: 
        token=authorization.split(" ",1)[1]
        try:
            payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM],issuer=ISSUER,options={"require": ["exp", "sub", "role", "iss"]},)
            return {"id": int(payload["sub"]), "role": payload["role"]}
        except (jwt.InvalidTokenError,ValueError):
            raise HTTPException(status_code=401 , detail="invalid token")

def verify_password(plain_password: str, hashed_password: str):
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8")
    )

def require_role(*allowed):
    def checker(user : dict = Depends(get_current_user)):
        if user["role"] not in allowed:
            raise HTTPException(status_code=403,detail="not allowed")
        return user
    return checker