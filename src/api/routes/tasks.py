from fastapi import APIRouter, BackgroundTasks, Query, Response

from src.api.dependencies import CurrentUser, Uow
from src.api.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from src.models.task import Priority, Status
from src.services.notifications import enqueue_notification
from src.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    uow: Uow,
    user: CurrentUser,
    status: Status | None = None,
    priority: Priority | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    return await TaskService(uow).list(user, status, priority, offset, limit)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, uow: Uow, user: CurrentUser):
    return await TaskService(uow).get(task_id, user)


@router.post("", response_model=TaskResponse)
async def create_task(
    data: TaskCreate, background: BackgroundTasks, uow: Uow, user: CurrentUser,
):
    task = await TaskService(uow).create(user, data.model_dump())
    background.add_task(enqueue_notification, user.email, task.title)
    return task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, data: TaskUpdate, uow: Uow, user: CurrentUser):
    return await TaskService(uow).update(
        task_id, user, data.model_dump(exclude_unset=True)
    )


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: int, uow: Uow, user: CurrentUser):
    await TaskService(uow).delete(task_id, user)
    return Response(status_code=204)
