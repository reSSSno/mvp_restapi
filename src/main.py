from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.api.routes import auth, tasks, users
from src.core.errors import AuthenticationError, ConflictError, NotFoundError

app = FastAPI(title="Task Management API", version="1.0.0")

app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(users.router)


@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, exc: ConflictError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(AuthenticationError)
async def auth_handler(request: Request, exc: AuthenticationError):
    return JSONResponse(
        status_code=401,
        content={"detail": str(exc)},
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
