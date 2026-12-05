from fastapi import APIRouter, Query

from src.api.dependencies import AdminUser, Uow
from src.api.schemas.user import RoleUpdate, UserResponse
from src.services.user_service import UserService

router = APIRouter(prefix="/admin/users", tags=["Administration"])


@router.get("", response_model=list[UserResponse])
async def list_users(
    uow: Uow, admin: AdminUser,
    offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100),
):
    return await uow.users.list(offset, limit)


@router.put("/{user_id}/role", response_model=UserResponse)
async def update_role(user_id: int, data: RoleUpdate, uow: Uow, admin: AdminUser):
    return await UserService(uow).change_role(user_id, data.role)
