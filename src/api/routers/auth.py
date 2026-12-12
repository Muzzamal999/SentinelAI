from fastapi import APIRouter, Depends, HTTPException

from src.api.schemas import CurrentUserOut, LoginRequest, LoginResponse
from src.api.security import create_access_token, get_current_user, verify_credentials

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    if not verify_credentials(payload.username, payload.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token, expires_in = create_access_token(payload.username)
    return LoginResponse(access_token=token, expires_in=expires_in)


@router.get("/auth/me", response_model=CurrentUserOut)
def me(username: str = Depends(get_current_user)) -> CurrentUserOut:
    return CurrentUserOut(username=username)
