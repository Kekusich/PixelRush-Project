from server.exceptions.base import AppException


class LobbyNotFoundError(AppException):
    status_code = 404
    error = "lobby_not_found"
    template = "Лобби не найдено"


class LobbyFullError(AppException):
    status_code = 409
    error = "lobby_full"
    template = "В лобби больше нет свободных мест"


class TeamFullError(AppException):
    status_code = 409
    error = "team_full"
    template = "Выбранная команда уже заполнена"


class LobbyForbiddenError(AppException):
    status_code = 403
    error = "lobby_forbidden"
    template = "Недостаточно прав для выполнения этого действия"