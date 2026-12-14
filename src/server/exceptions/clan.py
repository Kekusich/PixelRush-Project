from server.exceptions.base import AppException


class ClanNotFoundError(AppException):
    status_code = 404
    error = "clan_not_found"
    template = "Клан не найден"


class ClanNameTakenError(AppException):
    status_code = 409
    error = "clan_name_taken"
    template = "Клан с таким названием уже существует"


class AlreadyInClanError(AppException):
    status_code = 409
    error = "already_in_clan"
    template = "Вы уже состоите в клане"


class ClanFullError(AppException):
    status_code = 409
    error = "clan_full"
    template = "В клане не осталось свободных мест"


class NotInClanError(AppException):
    status_code = 400
    error = "not_in_clan"
    template = "Вы не состоите в клане"


class ClanForbiddenError(AppException):
    status_code = 403
    error = "clan_forbidden"
    template = "Только глава клана может выполнять это действие"


class NotClanMemberError(AppException):
    status_code = 404
    error = "clan_member_not_found"
    template = "Указанный пользователь не состоит в этом клане"


class AlreadyOwnerError(AppException):
    status_code = 400
    error = "already_owner"
    template = "Вы уже являетесь главой этого клана"
