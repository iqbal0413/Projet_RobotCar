from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import get_car_control_service, get_runtime
from app.core.runtime import RuntimeState
from app.schemas.car import (
    CommandFollowLine,
    CommandJoystick,
    CommandMovement,
    ConnectionRequest,
)
from app.schemas.responses import (
    CommandResult,
    ConnectionResult,
    MovementCommandResult,
    SessionResponse,
    TrajectoryErrorResponse,
    TrajectoryResponse,
)
from app.services.car_control import CarControlService

router = APIRouter()


@router.post("/control/request", response_model=ConnectionResult)
async def control_request(
    payload: ConnectionRequest,
    service: CarControlService = Depends(get_car_control_service),
):
    return await service.request_connection(payload)


def _run_algorithm(
    payload: CommandFollowLine,
    service: CarControlService,
    mode: str,
    topic_path: str,
) -> CommandResult:
    trajectory = service.run_algorithm(
        payload,
        f"car/{service.runtime.car_id}/control/command/{topic_path}",
        mode,
    )
    return CommandResult(status="ok", trajectory=trajectory)


@router.post("/control/command/follow/line", response_model=CommandResult)
def control_command_follow_line(
    payload: CommandFollowLine,
    service: CarControlService = Depends(get_car_control_service),
):
    return _run_algorithm(payload, service, "follow_line", "follow/line")


@router.post("/control/command/follow/wall", response_model=CommandResult)
def control_command_follow_wall(
    payload: CommandFollowLine,
    service: CarControlService = Depends(get_car_control_service),
):
    return _run_algorithm(payload, service, "follow_wall", "follow/wall")


@router.post("/control/command/avoid/topdown", response_model=CommandResult)
def control_command_avoid_topdown(
    payload: CommandFollowLine,
    service: CarControlService = Depends(get_car_control_service),
):
    return _run_algorithm(payload, service, "avoid_topdown", "avoid/topdown")


@router.post("/control/command/braitenberg", response_model=CommandResult)
def control_command_braitenberg(
    payload: CommandFollowLine,
    service: CarControlService = Depends(get_car_control_service),
):
    return _run_algorithm(payload, service, "braitenberg", "braitenberg")


@router.post(
    "/control/command/movement",
    response_model=MovementCommandResult,
    response_model_exclude_none=True,
)
def control_command_movement(
    payload: CommandMovement,
    service: CarControlService = Depends(get_car_control_service),
):
    error_message = service.run_movement(payload)
    if error_message is not None:
        return MovementCommandResult(status="error", message=error_message)
    return MovementCommandResult()


@router.post("/control/command/joystick", response_model=MovementCommandResult)
def control_command_joystick(
    payload: CommandJoystick,
    service: CarControlService = Depends(get_car_control_service),
):
    service.run_joystick(payload)
    return MovementCommandResult()


@router.get("/sensors", response_model=dict[str, Any] | None)
def get_sensors(runtime: RuntimeState = Depends(get_runtime)):
    return runtime.last_sensors


@router.get("/sessions", response_model=list[SessionResponse])
def get_sessions(service: CarControlService = Depends(get_car_control_service)):
    return service.list_sessions()


@router.get(
    "/sessions/{session_id}/trajectory",
    response_model=TrajectoryResponse | TrajectoryErrorResponse,
)
def get_trajectory(
    session_id: int,
    service: CarControlService = Depends(get_car_control_service),
):
    trajectory = service.get_trajectory(session_id)
    if trajectory is None:
        return {"error": "no telemetry found for this session"}
    return trajectory
