from server.exceptions.base import AppException


class MatchNotFoundError(AppException):
    status_code = 404
    error = "match_not_found"
    template = "Матч не найден или уже завершен"


class MatchForbiddenError(AppException):
    status_code = 403
    error = "forbidden"
    template = "Вы не являетесь участником этого матча"


class NotYourTurnError(AppException):
    status_code = 409
    error = "not_your_turn"
    template = "Сейчас ход другого игрока"


class InvalidMoveError(AppException):
    status_code = 400
    error = "invalid_move"
    template = "{reason}"


class LobbyNotReadyError(AppException):
    status_code = 409
    error = "lobby_not_ready"
    template = "{reason}"