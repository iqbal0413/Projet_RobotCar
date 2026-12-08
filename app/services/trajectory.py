import math

from app.models.models import RobotSession
from app.repositories.telemetry import TelemetryRepository

WHEEL_BASE = 22.6
PWM_TO_VCM = 0.0241
DT = 0.02


def compute_trajectory(
    session: RobotSession,
    telemetry_repository: TelemetryRepository,
) -> dict | None:
    if session.id is None:
        return None
    rows = telemetry_repository.list_for_session(session.id)
    if not rows:
        return None

    x, y, theta = 0.0, 0.0, 0.0
    points = [{"x": 0.0, "y": 0.0, "t": rows[0].timestamp}]
    for row in rows[1:]:
        vl = (row.left_pwm or 0) * PWM_TO_VCM
        vr = (row.right_pwm or 0) * PWM_TO_VCM
        velocity = (vl + vr) / 2.0
        omega = (vr - vl) / WHEEL_BASE
        theta += omega * DT
        x += velocity * math.cos(theta) * DT
        y += velocity * math.sin(theta) * DT
        points.append({"x": round(x, 2), "y": round(y, 2), "t": row.timestamp})

    return {
        "session_id": session.id,
        "mode": session.mode,
        "started_at": session.started_at,
        "stopped_at": session.stopped_at,
        "total_points": len(points),
        "points": points,
    }
