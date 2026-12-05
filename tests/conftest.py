import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from testcontainers.postgres import PostgresContainer


@pytest.fixture(scope="session")
def postgres():
    with PostgresContainer("postgres:16-alpine") as container:
        url = container.get_connection_url().replace(
            "postgresql+psycopg2://", "postgresql+asyncpg://"
        )
        os.environ["DATABASE_URL"] = url
        yield url


@pytest_asyncio.fixture
async def client(postgres, monkeypatch):
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from src.api.dependencies import get_uow
    from src.main import app
    from src.models import Base
    from src.utils.unit_of_work import UnitOfWork

    engine = create_async_engine(postgres)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override():
        async with factory() as session:
            yield UnitOfWork(session)

    app.dependency_overrides[get_uow] = override
    monkeypatch.setattr("src.api.routes.tasks.enqueue_notification", lambda *args: None)
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as http:
            yield http, factory
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()
