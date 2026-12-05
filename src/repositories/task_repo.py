from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.task import Task


class TaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, task_id: int, owner_id: int | None) -> Task | None:
        query = select(Task).where(Task.id == task_id)
        if owner_id is not None:
            query = query.where(Task.user_id == owner_id)
        return await self.session.scalar(query)

    async def list(
        self,
        owner_id: int | None,
        status: str | None,
        priority: str | None,
        offset: int,
        limit: int,
    ) -> list[Task]:
        query = select(Task)
        if owner_id is not None:
            query = query.where(Task.user_id == owner_id)
        if status is not None:
            query = query.where(Task.status == status)
        if priority is not None:
            query = query.where(Task.priority == priority)
        result = await self.session.scalars(
            query.order_by(Task.id).offset(offset).limit(limit)
        )
        return list(result)

    def add(self, task: Task) -> None:
        self.session.add(task)

    async def delete(self, task: Task) -> None:
        await self.session.delete(task)
