from enum import StrEnum, IntEnum


class WsChannel(StrEnum):
    CANVAS = "canvas" 
    LOBBY = "lobby" 
    MATCH = "match"

class WsCloseCode(IntEnum):
    UNAUTHORIZED = 4401 
    UNKNOWN_CHANNEL = 4404

class WsErrorCode(StrEnum):
    INVALID_JSON = "invalid_json" 
    INVALID_MESSAGE = "invalid_message" 
    WRONG_CHANNEL = "wrong_channel"

class WsConnectionState(StrEnum):
    CONNECTING = "connecting"
    ONLINE = "online"
    OFFLINE = "offline"