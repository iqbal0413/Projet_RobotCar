import asyncio
from collections.abc import AsyncIterator

import httpx
from paho.mqtt import client as mqtt_client

from app.core.exceptions import (
    CameraUnavailableError,
    CarNotConnectedError,
    MQTTUnavailableError,
)
from app.core.runtime import RuntimeState
from app.infrastructure.mqtt.client import sign_and_publish
from app.schemas.car import CameraRequest, CameraRequestStatus
from app.utils.tls import get_cert_and_key


class CameraService:
    def __init__(
        self, runtime: RuntimeState, client: mqtt_client.Client | None
    ):
        self.runtime = runtime
        self.client = client

    async def request(self, payload: CameraRequest) -> dict[str, str]:
        if self.runtime.car_id is None or self.runtime.active_key is None:
            raise CarNotConnectedError("Connect to a car before requesting its camera")
        if self.client is None:
            raise MQTTUnavailableError("MQTT not connected")

        self.runtime.camera_event.clear()
        self.runtime.camera_status = None
        payload.client_id = self.runtime.client_id or ""
        sign_and_publish(
            client=self.client,
            topic=f"car/{self.runtime.car_id}/control/camera/request",
            payload=payload,
            secret_key=self.runtime.active_key.encode(),
        )

        try:
            await asyncio.wait_for(self.runtime.camera_event.wait(), timeout=10.0)
        except asyncio.TimeoutError:
            return {"status": "timeout", "message": "Car did not respond"}

        if self.runtime.camera_status == CameraRequestStatus.ACCEPTED:
            return {
                "status": CameraRequestStatus.ACCEPTED.value,
                "message": "Camera ON",
                "url": self.runtime.camera_url or "",
            }
        if self.runtime.camera_status == CameraRequestStatus.DISCONNECTED:
            return {
                "status": CameraRequestStatus.DISCONNECTED.value,
                "message": "Camera OFF",
            }
        return {
            "status": CameraRequestStatus.REJECTED.value,
            "message": "Camera request rejected",
        }

    def stream(self) -> AsyncIterator[bytes]:
        camera_url = self.runtime.camera_url
        if camera_url is None:
            raise CameraUnavailableError("Camera is not connected")
        cert_path, key_path, _ = get_cert_and_key()

        async def generate() -> AsyncIterator[bytes]:
            async with httpx.AsyncClient(
                cert=(cert_path, key_path),
                verify=False,
            ) as client:
                async with client.stream("GET", camera_url) as response:
                    response.raise_for_status()
                    async for chunk in response.aiter_bytes():
                        yield chunk

        return generate()
