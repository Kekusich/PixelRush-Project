from typing import Any


class AppException(Exception):
    status_code: int = 500
    error: str = "internal_error"
    template: str = "Internal server error"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._kw = kwargs
        self.message = self.template.format(**self._kw)
        super().__init__(self.message)
