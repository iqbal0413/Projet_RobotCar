from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.deps import get_camera_service
from app.schemas.car import CameraRequest
from app.schemas.responses import CameraRequestResult
from app.services.camera import CameraService

router = APIRouter()


@router.post(
    "/request",
    response_model=CameraRequestResult,
    response_model_exclude_none=True,
)
async def camera_request(
    payload: CameraRequest,
    service: CameraService = Depends(get_camera_service),
):
    return await service.request(payload)


@router.get("/stream")
async def camera_stream(
    service: CameraService = Depends(get_camera_service),
):
    return StreamingResponse(
        service.stream(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )
