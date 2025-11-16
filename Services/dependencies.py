from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from typing import Dict

SECRET_KEY = "this-is-SOA-121-Super-Secret-Key"
ALGORITHM = "HS256"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/bff/login")

async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        user_id: int = payload.get("id")
        role: str = payload.get("role")
        
        if username is None or user_id is None or role is None:
            raise credentials_exception
        return {"username": username, "id": user_id, "email": payload.get("email"), "role": role}
        
    except JWTError as e:
        print(f"JWT Error: {e}")
        raise credentials_exception

async def get_contributor_user(current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["Contributor", "Moderator"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền thực hiện chức năng này."
        )
    return current_user

async def get_moderator_user(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "Moderator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ Quản trị viên (Moderator) mới có quyền truy cập."
        )
    return current_user