from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from src.core.errors import AuthenticationError, ConflictError, NotFoundError
from src.core.security import hash_password, verify_password
from src.models.user import Role, User
from src.utils.unit_of_work import UnitOfWork


class UserService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def register(self, email: str, password: str, name: str) -> User:
        email = email.lower()
        if await self.uow.users.by_email(email):
            raise ConflictError("Email already registered")
        user = User(
            email=email,
            hashed_password=await run_in_threadpool(hash_password, password),
            name=name,
            role=Role.USER,
        )
        self.uow.users.add(user)
        try:
            await self.uow.commit()
        except IntegrityError as exc:
            await self.uow.rollback()
            raise ConflictError("Email already registered") from exc
        await self.uow.refresh(user)
        return user

    async def authenticate(self, email: str, password: str) -> User:
        user = await self.uow.users.by_email(email.lower())
        if not user or not await run_in_threadpool(
            verify_password, password, user.hashed_password
        ):
            raise AuthenticationError("Invalid credentials")
        return user

    async def change_role(self, user_id: int, role: Role) -> User:
        user = await self.uow.users.get(user_id)
        if user is None:
            raise NotFoundError("User not found")
        user.role = role
        await self.uow.commit()
        await self.uow.refresh(user)
        return user
