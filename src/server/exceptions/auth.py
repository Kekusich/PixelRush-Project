from server.exceptions.base import AppException


class UnauthorizedError(AppException):
    status_code = 401
    error = "unauthorized"
    template = "Недействительный или отсутствующий токен"


class InvalidCredentialsError(AppException):
    status_code = 401
    error = "invalid_credentials"
    template = "Неправильный email или пароль!"


class EmailTakenError(AppException):
    status_code = 409
    error = "email_taken"
    template = "Данный email уже зарегистрирован!"


class NicknameTakenError(AppException):
    status_code = 409
    error = "nickname_taken"
    template = "Данное имя уже занято!"


class InvalidAvatarError(AppException):
    status_code = 400
    error = "invalid_avatar"
    template = "{reason}"


class InvalidCodeError(AppException):
    status_code = 400
    error = "invalid_code"
    template = "Код неверный или устарел. Проверьте код или запросите новый."


class CodeLimitError(AppException):
    status_code = 429
    error = "code_limit"
    template = "Повторную отправку можно запросить через минуту."


class MailError(AppException):
    status_code = 503
    error = "mail_unavailable"
    template = "Не удалось отправить письмо. Попробуйте позже."
