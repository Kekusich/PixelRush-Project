from server.exceptions.base import AppException


class UnauthorizedError(AppException):
    status_code = 401
    template = "Session token is missing or invalid"


class InvalidCredentialsError(AppException):
    status_code = 401
    template = "Invalid email or password"


class EmailTakenError(AppException):
    status_code = 409
    template = "Email already registered"


class NicknameTakenError(AppException):
    status_code = 409
    template = "Nickname already taken"