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


class WsConnectionState(StrEnum):
    CONNECTING = "connecting"
    ONLINE = "online"
    OFFLINE = "offline"
