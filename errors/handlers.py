from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from errors.auth_unavailable import AuthUnavailable
from errors.conflict import Conflict
from errors.forbidden import Forbidden
from errors.llm_unavailable import LLMUnavailable
from errors.not_found import NotFound
from errors.unauthorized import Unauthorized


def register_error_handlers(app: FastAPI):
    @app.exception_handler(NotFound)
    async def not_found(request: Request, error: NotFound):
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(Conflict)
    async def conflict(request: Request, error: Conflict):
        return JSONResponse(status_code=409, content={"detail": str(error)})

    @app.exception_handler(Unauthorized)
    async def unauthorized(request: Request, error: Unauthorized):
        return JSONResponse(status_code=401, content={"detail": "Não autenticado"})

    @app.exception_handler(Forbidden)
    async def forbidden(request: Request, error: Forbidden):
        return JSONResponse(status_code=403, content={"detail": "Acesso negado"})

    @app.exception_handler(AuthUnavailable)
    async def auth_unavailable(request: Request, error: AuthUnavailable):
        return JSONResponse(
            status_code=503, content={"detail": "Não foi possível verificar o login"}
        )

    @app.exception_handler(LLMUnavailable)
    async def llm_unavailable(request: Request, error: LLMUnavailable):
        return JSONResponse(status_code=503, content={"detail": "O modelo de linguagem não está disponível"})
