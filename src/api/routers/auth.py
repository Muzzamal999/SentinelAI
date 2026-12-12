from fastapi import APIRouter, Depends, HTTPException

from src.api import capture_manager
from src.api.schemas import CurrentUserOut, LoginRequest, LoginResponse
from src.api.security import create_access_token, get_current_user, verify_credentials
from src.utils.config import load_config

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    if not verify_credentials(payload.username, payload.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token, expires_in = create_access_token(payload.username)

    capture_started = False
    capture_message = None
    if load_config()["live_capture"]["auto_start_on_login"]:
        capture_started, capture_message = capture_manager.start_capture()

    return LoginResponse(
        access_token=token,
        expires_in=expires_in,
        capture_auto_started=capture_started,
        capture_message=capture_message,
    )


@router.get("/auth/me", response_model=CurrentUserOut)
def me(username: str = Depends(get_current_user)) -> CurrentUserOut:
    return CurrentUserOut(username=username)
