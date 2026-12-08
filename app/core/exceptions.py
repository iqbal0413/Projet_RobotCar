class ApplicationError(Exception):
    status_code = 400

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class CarNotConnectedError(ApplicationError):
    status_code = 409


class MQTTUnavailableError(ApplicationError):
    status_code = 503


class CameraUnavailableError(ApplicationError):
    status_code = 503
