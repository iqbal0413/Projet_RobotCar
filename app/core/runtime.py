import asyncio
from dataclasses import dataclass, field
from typing import Any

from paho.mqtt.client import Client

from app.schemas.car import CameraRequestStatus


@dataclass
class RuntimeState:
    event_loop: asyncio.AbstractEventLoop | None = None
    mqtt_client: Client | None = None
    client_id: str | None = None
    car_id: str | None = None
    camera_status: CameraRequestStatus | None = None
    camera_url: str | None = None
    pending_key: str | None = None
    active_key: str | None = None
    connection_event: asyncio.Event = field(default_factory=asyncio.Event)
    connection_accepted: bool = False
    camera_event: asyncio.Event = field(default_factory=asyncio.Event)
    active_session_id: int | None = None
    last_sensors: dict[str, Any] | None = None
    last_trajectory: dict[str, Any] | None = None

    def notify_connection(self) -> None:
        self._notify(self.connection_event)

    def notify_camera(self) -> None:
        self._notify(self.camera_event)

    def _notify(self, event: asyncio.Event) -> None:
        if self.event_loop is not None and self.event_loop.is_running():
            self.event_loop.call_soon_threadsafe(event.set)
        else:
            event.set()
