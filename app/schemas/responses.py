from typing import Literal

from pydantic import BaseModel


class ConnectionResult(BaseModel):
    status: Literal["connected", "rejected", "timeout"]
    message: str | None = None


class TrajectoryPoint(BaseModel):
    x: float
    y: float
    t: str


class TrajectoryResponse(BaseModel):
    session_id: int
    mode: str | None = None
    started_at: str | None = None
    stopped_at: str | None = None
    total_points: int
    points: list[TrajectoryPoint]


class CommandResult(BaseModel):
    status: Literal["ok"] = "ok"
    trajectory: TrajectoryResponse | None = None


class MovementCommandResult(BaseModel):
    status: Literal["ok", "error"] = "ok"
    message: str | None = None


class SessionResponse(BaseModel):
    id: int
    mode: str
    started_at: str
    stopped_at: str | None = None


class TrajectoryErrorResponse(BaseModel):
    error: str


class CameraRequestResult(BaseModel):
    status: Literal["accepted", "rejected", "disconnected", "timeout"]
    message: str
    url: str | None = None


class ClientStatusResponse(BaseModel):
    status: Literal["connected", "disconnected"]
    client_id: str | None = None
    car_id: str | None = None
