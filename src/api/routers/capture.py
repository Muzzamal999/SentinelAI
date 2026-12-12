"""Manual controls for the Phase 9 auto-started capture process — status,
and an explicit start/stop for cases other than login (e.g. after fixing
a permission problem, without needing to log out and back in)."""

from fastapi import APIRouter

from src.api import capture_manager
from src.api.schemas import CaptureActionOut, CaptureStartRequest, CaptureStatusOut

router = APIRouter(tags=["capture"], prefix="/capture")


@router.get("/status", response_model=CaptureStatusOut)
def get_status() -> CaptureStatusOut:
    return CaptureStatusOut(**capture_manager.status())


@router.post("/start", response_model=CaptureActionOut)
def start(payload: CaptureStartRequest) -> CaptureActionOut:
    success, message = capture_manager.start_capture(payload.interface)
    return CaptureActionOut(success=success, message=message)


@router.post("/stop", response_model=CaptureActionOut)
def stop() -> CaptureActionOut:
    success, message = capture_manager.stop_capture()
    return CaptureActionOut(success=success, message=message)
