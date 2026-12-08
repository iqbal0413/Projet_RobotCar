import asyncio

from paho.mqtt import client as mqtt_client
from sqlmodel import Session

from app.core.exceptions import (
    CarNotConnectedError,
    MQTTUnavailableError,
)
from app.core.runtime import RuntimeState
from app.infrastructure.mqtt.client import sign_and_publish
from app.models.models import RobotSession
from app.repositories.commands import CommandRepository
from app.repositories.sessions import SessionRepository
from app.repositories.telemetry import TelemetryRepository
from app.schemas.car import (
    CommandFollowLine,
    CommandJoystick,
    CommandMovement,
    ConnectionRequest,
    ConnectionRequestMQTT,
)
from app.services.trajectory import compute_trajectory

MOVEMENT_COMMANDS = {
    "move_forward",
    "move_backward",
    "strafe_right",
    "strafe_left",
    "rotate_cw",
    "rotate_ccw",
    "diagonal_front_right",
    "diagonal_front_left",
    "diagonal_rear_right",
    "diagonal_rear_left",
    "arc_right_gentle",
    "arc_left_gentle",
    "arc_right_sharp",
    "arc_left_sharp",
}


class CarControlService:
    def __init__(
        self,
        db: Session,
        runtime: RuntimeState,
        client: mqtt_client.Client | None,
    ):
        self.runtime = runtime
        self.client = client
        self.sessions = SessionRepository(db)
        self.commands = CommandRepository(db)
        self.telemetry = TelemetryRepository(db)

    def _mqtt_client(self) -> mqtt_client.Client:
        if self.client is None:
            raise MQTTUnavailableError("MQTT not connected")
        return self.client

    async def request_connection(
        self, payload: ConnectionRequest
    ) -> dict[str, str]:
        client = self._mqtt_client()
        self.runtime.connection_event.clear()
        self.runtime.pending_key = payload.car_key
        client.subscribe(f"car/{payload.car_id}/control/response")

        mqtt_payload = ConnectionRequestMQTT(
            car_id=payload.car_id,
            client_id=self.runtime.client_id or "",
            timestamp=payload.timestamp,
        )
        sign_and_publish(
            client=client,
            topic=f"car/{payload.car_id}/control/request",
            payload=mqtt_payload,
            secret_key=payload.car_key.strip().encode(),
        )

        try:
            await asyncio.wait_for(self.runtime.connection_event.wait(), timeout=15.0)
        except asyncio.TimeoutError:
            self.runtime.pending_key = None
            return {"status": "timeout", "message": "Car did not respond"}

        if not self.runtime.connection_accepted:
            return {"status": "rejected"}
        client.subscribe(f"car/{payload.car_id}/map")
        client.subscribe(f"car/{payload.car_id}/control/camera/response")
        client.subscribe(f"car/{payload.car_id}/telemetry")
        return {"status": "connected"}

    def _active_key(self) -> bytes:
        if self.runtime.active_key is None or self.runtime.car_id is None:
            raise CarNotConnectedError("Connect to a car before sending commands")
        return self.runtime.active_key.encode()

    def _record_command(self, mode: str, action: str) -> None:
        session_id = self.runtime.active_session_id
        if session_id is not None:
            self.commands.create(session_id, mode, action)

    def run_algorithm(
        self,
        payload: CommandFollowLine,
        topic: str,
        mode: str,
    ) -> dict | None:
        client = self._mqtt_client()
        secret_key = self._active_key()
        payload.client_id = self.runtime.client_id or ""

        if payload.action == "start":
            session = self.sessions.create(mode)
            self.runtime.active_session_id = session.id

        self._record_command(mode, payload.action)
        closed_session_id = self.runtime.active_session_id
        trajectory = None
        if payload.action == "stop" and closed_session_id is not None:
            session = self.sessions.get(closed_session_id)
            self.sessions.close(closed_session_id)
            self.runtime.active_session_id = None
            if session is not None:
                trajectory = compute_trajectory(session, self.telemetry)
            self.runtime.last_trajectory = trajectory

        sign_and_publish(
            client=client,
            topic=topic,
            payload=payload,
            secret_key=secret_key,
        )
        return trajectory

    def run_movement(self, payload: CommandMovement) -> str | None:
        client = self._mqtt_client()
        secret_key = self._active_key()
        if payload.command not in MOVEMENT_COMMANDS:
            return f"Unknown command: {payload.command}"
        payload.client_id = self.runtime.client_id
        self._record_command(payload.command, "execute")
        sign_and_publish(
            client=client,
            topic=f"car/{self.runtime.car_id}/control/command/movement",
            payload=payload,
            secret_key=secret_key,
        )
        return None

    def run_joystick(self, payload: CommandJoystick) -> None:
        client = self._mqtt_client()
        secret_key = self._active_key()
        payload.client_id = self.runtime.client_id or ""
        sign_and_publish(
            client=client,
            topic=f"car/{self.runtime.car_id}/control/command/joystick",
            payload=payload,
            secret_key=secret_key,
        )

    def list_sessions(self) -> list[RobotSession]:
        return self.sessions.list_recent()

    def get_trajectory(self, session_id: int) -> dict | None:
        session = self.sessions.get(session_id)
        if session is None:
            return None
        return compute_trajectory(session, self.telemetry)
