from fastapi import APIRouter, Depends

from app.api.deps import get_runtime
from app.core.runtime import RuntimeState
from app.schemas.responses import ClientStatusResponse

router = APIRouter()


@router.get("/status", response_model=ClientStatusResponse)
def get_client_status(runtime: RuntimeState = Depends(get_runtime)):
    return ClientStatusResponse(
        status="connected" if runtime.car_id else "disconnected",
        client_id=runtime.client_id,
        car_id=runtime.car_id,
    )
