from typing import Any, Callable

from app.core.runtime import RuntimeState
from app.schemas.car import (
    CameraRequestStatus,
    CameraResponse,
    ConnectionResponse,
    ConnectionStatus,
)


def handle_control_response(runtime: RuntimeState, payload: dict[str, Any]) -> None:
    response = ConnectionResponse(**payload.get("data", {}))
    if response.status == ConnectionStatus.ACCEPTED and runtime.pending_key:
        runtime.car_id = response.car_id
        runtime.active_key = runtime.pending_key
        runtime.pending_key = None
        runtime.connection_accepted = True
        runtime.notify_connection()
    elif response.status in (
        ConnectionStatus.DISCONNECTED,
        ConnectionStatus.REJECTED,
    ):
        runtime.car_id = None
        runtime.active_key = None
        runtime.connection_accepted = False
        runtime.notify_connection()


def handle_camera_response(runtime: RuntimeState, payload: dict[str, Any]) -> None:
    response = CameraResponse(**payload.get("data", {}))
    runtime.camera_status = response.status
    if response.status == CameraRequestStatus.ACCEPTED:
        runtime.camera_url = (
            f"https://{response.car_ip}:{response.port}{response.path}"
        )
    else:
        runtime.camera_url = None
    runtime.notify_camera()


def handle_telemetry(runtime: RuntimeState, payload: dict[str, Any]) -> None:
    data = payload.get("data", payload)
    sensors = data.get("sensors", {})
    runtime.last_sensors = {
        "left": sensors.get("left"),
        "right": sensors.get("right"),
        "front": sensors.get("front"),
    }


def create_topic_handlers(
    runtime: RuntimeState,
) -> dict[str, Callable[[dict[str, Any]], None]]:
    return {
        "control/response": lambda payload: handle_control_response(runtime, payload),
        "control/camera/response": lambda payload: handle_camera_response(
            runtime, payload
        ),
        "telemetry": lambda payload: handle_telemetry(runtime, payload),
    }
