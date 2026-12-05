from src.core.errors import NotFoundError
from src.models.task import Task
from src.models.user import Role, User
from src.utils.unit_of_work import UnitOfWork


class TaskService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    @staticmethod
    def owner_scope(user: User) -> int | None:
        return None if user.role == Role.ADMIN else user.id

    async def get(self, task_id: int, user: User) -> Task:
        task = await self.uow.tasks.get(task_id, self.owner_scope(user))
        if task is None:
            raise NotFoundError("Task not found")
        return task

    async def list(
        self, user: User, status: str | None, priority: str | None,
        offset: int, limit: int,
    ) -> list[Task]:
        return await self.uow.tasks.list(
            self.owner_scope(user), status, priority, offset, limit
        )

    async def create(self, user: User, values: dict) -> Task:
        task = Task(user_id=user.id, **values)
        self.uow.tasks.add(task)
        await self.uow.commit()
        await self.uow.refresh(task)
        return task

    async def update(self, task_id: int, user: User, values: dict) -> Task:
        task = await self.get(task_id, user)
        for field, value in values.items():
            setattr(task, field, value)
        await self.uow.commit()
        await self.uow.refresh(task)
        return task

    async def delete(self, task_id: int, user: User) -> None:
        task = await self.get(task_id, user)
        await self.uow.tasks.delete(task)
        await self.uow.commit()
