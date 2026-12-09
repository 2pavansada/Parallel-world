from shared.api_models import ErrorDetail


class ServiceError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.detail = ErrorDetail(code=code, message=message)


def missing(entity: str) -> ServiceError:
    return ServiceError(404, "ENTITY_NOT_FOUND", f"{entity} was not found.")
