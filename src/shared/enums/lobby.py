from enum import StrEnum


class LobbyMode(StrEnum):
    CLASH = "clash"
    CORRIDOR = "corridor"


class LobbyFormat(StrEnum):
    ONE_VS_ONE = "1x1"     # Столкновение 1x1
    TWO_VS_TWO = "2x2"     # Столкновение 2x2
    DUEL = "2p"            # Коридор дуэль (2 игрока)
    FFA = "4p"             # Коридор каждый сам за себя (4 игрока)


class TeamColor(StrEnum):
    AZURE = "azure"
    RUBY = "ruby" 


class LobbyStatus(StrEnum):
    WAITING = "waiting"
    COUNTDOWN = "countdown"
    STARTED = "started"