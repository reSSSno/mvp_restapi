import asyncio

from src.core.config import get_settings
from src.core.database import engine, session_factory
from src.models.user import Role
from src.services.user_service import UserService
from src.utils.unit_of_work import UnitOfWork


async def main() -> None:
    settings = get_settings()
    if not settings.admin_email or not settings.admin_password:
        return
    if not 8 <= len(settings.admin_password.encode()) <= 72:
        raise ValueError("ADMIN_PASSWORD must contain 8–72 bytes")
    async with session_factory() as session:
        uow = UnitOfWork(session)
        service = UserService(uow)
        user = await uow.users.by_email(settings.admin_email.lower())
        if user is None:
            user = await service.register(
                settings.admin_email, settings.admin_password, "Administrator"
            )
            await service.change_role(user.id, Role.ADMIN)
        elif user.role != Role.ADMIN:
            raise RuntimeError("Configured administrator email is already registered")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
