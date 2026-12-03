from server.exceptions.base import AppException


class UnauthorizedError(AppException):
    status_code = 401
    template = "Session token is missing or invalid"


class InvalidCredentialsError(AppException):
    status_code = 401
    template = "Неправильный email или пароль!"


class EmailTakenError(AppException):
    status_code = 409
    template = "Данный email уже зарегистрирован!"


class NicknameTakenError(AppException):
    status_code = 409
    template = "Данное имя уже занято!"


class AvatarTooLargeError(AppException):
    status_code = 413
    template = "Файл аватара больше 2 МБ!"


class UnsupportedAvatarTypeError(AppException):
    status_code = 415
    template = "Поддерживаются только форматы PNG и JPG!"