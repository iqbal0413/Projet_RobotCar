from fastapi import Depends, Request
from sqlmodel import Session

from app.core.runtime import RuntimeState
from app.database.db import get_db
from app.services.camera import CameraService
from app.services.car_control import CarControlService


def get_runtime(request: Request) -> RuntimeState:
    return request.app.state.runtime


def get_car_control_service(
    db: Session = Depends(get_db),
    runtime: RuntimeState = Depends(get_runtime),
) -> CarControlService:
    return CarControlService(db, runtime, runtime.mqtt_client)


def get_camera_service(
    runtime: RuntimeState = Depends(get_runtime),
) -> CameraService:
    return CameraService(runtime, runtime.mqtt_client)

