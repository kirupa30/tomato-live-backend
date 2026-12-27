from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import verify_access_token

bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    payload = verify_access_token(credentials.credentials)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return payload


def require_role(required_role: str):
    def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user.get("role") != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource"
            )

        return current_user

    return role_checker


def get_current_customer(
    current_user: dict = Depends(require_role("customer"))
):
    return current_user
def get_current_rider(
    current_user: dict = Depends(require_role("rider"))
):
    return current_user
def get_current_admin(
    current_user: dict = Depends(require_role("admin"))
):
    return current_user
def get_current_restaurant(
    current_user: dict = Depends(require_role("restaurant"))
):
    return current_user