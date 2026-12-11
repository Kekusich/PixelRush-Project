from server.exceptions.base import AppException


class CanvasNotStartedError(AppException):
    status_code = 503
    error = "canvas_unavailable"
    template = "Сервис холста временно недоступен, попробуйте позже"
