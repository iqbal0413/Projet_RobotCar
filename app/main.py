import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import v1_router
from app.core.exceptions import ApplicationError
from app.core.runtime import RuntimeState
from app.database.db import init_db
from app.infrastructure.mqtt.client import create_mqtt_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    runtime = RuntimeState()
    runtime.event_loop = asyncio.get_running_loop()
    app.state.runtime = runtime
    runtime.mqtt_client = create_mqtt_client(runtime)
    runtime.mqtt_client.loop_start()
    yield
    runtime.mqtt_client.loop_stop()
    runtime.mqtt_client.disconnect()


app = FastAPI(lifespan=lifespan)


@app.exception_handler(ApplicationError)
async def handle_application_error(_request: Request, exc: ApplicationError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router, prefix="/api/v1")


