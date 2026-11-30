from fastapi import APIRouter, Depends, HTTPException

from routes.security import require_role
from schemas.user import UserCreate, UserOut
from services.users import UserService

router = APIRouter(prefix="/users", tags=["users"])


def get_user_service():
    return UserService()


@router.get("", response_model=list[UserOut])
async def list_users(service: UserService = Depends(get_user_service)):
    return await service.list()


@router.get("/{user_id}", response_model=UserOut)
async def get_user(user_id: int, service: UserService = Depends(get_user_service)):
    return await service.get(user_id)


@router.post(
    "",
    response_model=UserOut,
    status_code=201,
    dependencies=[Depends(require_role("admin"))],
)
async def create_user(body: UserCreate, service: UserService = Depends(get_user_service)):
    try:
        return await service.create(body.name, body.email)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
