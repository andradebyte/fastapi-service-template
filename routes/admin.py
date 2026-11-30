from fastapi import APIRouter, Depends

from routes import users
from routes.security import csrf_guard, current_user

# tudo em /admin exige usuário logado na API de autenticação e barra escrita vinda de outro site
router = APIRouter(prefix="/admin", dependencies=[Depends(csrf_guard), Depends(current_user)])
router.include_router(users.router)
