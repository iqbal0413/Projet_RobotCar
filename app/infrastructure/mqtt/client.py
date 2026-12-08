import hashlib
import hmac
import json
from typing import Any

from paho.mqtt import client as mqtt_client
from pydantic import BaseModel

from app.core.runtime import RuntimeState
from app.infrastructure.mqtt.handlers import create_topic_handlers
from app.utils.tls import get_cert_and_key, get_cn_from_cert

BROKER = "192.168.137.1"
PORT = 8883


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sign_and_publish(
    client: mqtt_client.Client,
    topic: str,
    secret_key: bytes,
    payload: BaseModel,
) -> None:
    data_dict = payload.model_dump(mode="json", exclude_none=True)
    json_data = canonical_json(data_dict)
    signature = hmac.new(
        secret_key, json_data.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    signed = {"data": data_dict, "signature": signature}
    client.publish(topic, canonical_json(signed))


def create_mqtt_client(runtime: RuntimeState) -> mqtt_client.Client:
    cert_path, key_path, ca_file = get_cert_and_key()
    runtime.client_id = get_cn_from_cert(cert_path)
    topic_handlers = create_topic_handlers(runtime)

    def on_connect(client, userdata, flags, rc) -> None:
        client.subscribe("car/+/telemetry")
        print("Connected with code:", rc)

    def on_message(client, userdata, message) -> None:
        topic_key = "/".join(message.topic.split("/")[2:])
        payload = json.loads(message.payload)
        handler = topic_handlers.get(topic_key)
        if handler is None:
            print(f"No handler for topic: {message.topic}")
            return
        handler(payload)

    client = mqtt_client.Client(
        client_id=runtime.client_id,
        protocol=mqtt_client.MQTTv311,
    )
    client.tls_set(
        ca_certs=ca_file,
        certfile=cert_path,
        keyfile=key_path,
    )
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT)
    return client
