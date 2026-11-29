from fastapi import HTTPException

from ..schemas import ErrorResponse

VALIDATION_RESPONSE = {422: {"model": ErrorResponse}}


def api_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})
