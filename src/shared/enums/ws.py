from enum import IntEnum, StrEnum


class WsChannel(StrEnum):
    CANVAS = "canvas"
    LOBBY = "lobby"
    MATCH = "match"


class WsCloseCode(IntEnum):
    FORBIDDEN = 4003  # Forbidden / Policy Violation: ошибка авторизации
    NOT_FOUND = 4004  # Not Found: недопустимый канал


class WsErrorCode(StrEnum):
    INVALID_JSON = "invalid_json"
    INVALID_MESSAGE = "invalid_message"
    WRONG_CHANNEL = "wrong_channel"
    INVALID_COLOR = "invalid_color"
    INVALID_POSITION = "invalid_position"
    SERVICE_UNAVAILABLE = "service_unavailable"
    LOBBY_NOT_FOUND = "lobby_not_found"
    LOBBY_FULL = "lobby_full"
    TEAM_FULL = "team_full"
    FORBIDDEN = "forbidden"
    INVALID_ACTION = "invalid_action"
    MATCH_NOT_FOUND = "match_not_found"
    NOT_YOUR_TURN = "not_your_turn"
    INVALID_MOVE = "invalid_move"
    NO_WALLS_LEFT = "no_walls_left"
    LOBBY_NOT_READY = "lobby_not_ready"

class WsConnectionState(StrEnum):
    CONNECTING = "connecting"
    ONLINE = "online"
    OFFLINE = "offline"
