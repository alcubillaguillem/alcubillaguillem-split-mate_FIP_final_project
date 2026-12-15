"""The FastAPI application: routers, static files, and one handler that turns every error into a sentence."""
import mimetypes
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from src.data import database
from src.errors import AppError
from src.routes import auth_routes, group_routes, pages, receipt_routes

mimetypes.add_type("application/manifest+json", ".webmanifest")  # the install manifest of the web app


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.run_migrations()
    yield


app = FastAPI(title="SplitMate", lifespan=lifespan)
app.include_router(auth_routes.router)
app.include_router(group_routes.router)
app.include_router(receipt_routes.router)
app.include_router(pages.router)
app.mount("/static", StaticFiles(directory=pages.STATIC), name="static")


@app.middleware("http")
async def revalidate(request: Request, call_next):
    """The browser asks again every time (a cheap 304 when nothing changed), so a new version is never hidden by its cache."""
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", "no-cache")
    return response


@app.exception_handler(AppError)
def app_error(request: Request, error: AppError):
    return JSONResponse({"error": error.message}, status_code=error.status)


@app.exception_handler(RequestValidationError)
def bad_input(request: Request, error: RequestValidationError):
    return JSONResponse({"error": "Some fields are missing or have the wrong type"}, status_code=422)


@app.exception_handler(HTTPException)
def http_error(request: Request, error: HTTPException):
    message = "Page not found" if error.status_code == 404 else str(error.detail)
    return JSONResponse({"error": message}, status_code=error.status_code)
