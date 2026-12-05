from fastapi import APIRouter

from src.api.dependencies import CurrentUser, Uow
from src.api.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from src.api.schemas.user import UserResponse
from src.core.security import create_token
from src.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(data: RegisterRequest, uow: Uow):
    return await UserService(uow).register(data.email, data.password, data.name)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, uow: Uow):
    user = await UserService(uow).authenticate(data.email, data.password)
    return TokenResponse(access_token=create_token(user.id))


@router.get("/profile", response_model=UserResponse)
async def profile(user: CurrentUser):
    return user
