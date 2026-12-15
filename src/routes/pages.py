"""HTML pages. Pages behind sign-in send a visitor with no session to /login (303)."""
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

from src.data import database
from src.deps import COOKIE
from src.errors import NotSignedIn
from src.services import auth_service

router = APIRouter()
STATIC = Path(__file__).resolve().parents[1] / "static"


def _signed_in(request: Request) -> bool:
    try:
        auth_service.user_for_session(request.cookies.get(COOKIE))
        return True
    except NotSignedIn:
        return False


def _page(request: Request, name: str, needs_session: bool = True):
    if needs_session and not _signed_in(request):
        return RedirectResponse("/login", status_code=303)
    return FileResponse(STATIC / name)


@router.get("/")
def home(request: Request):
    return RedirectResponse("/groups" if _signed_in(request) else "/login", status_code=303)


@router.get("/login")
def login_page(request: Request):
    return _page(request, "login.html", needs_session=False)


@router.get("/register")
def register_page(request: Request):
    return _page(request, "register.html", needs_session=False)


@router.get("/groups")
def groups_page(request: Request):
    return _page(request, "groups.html")


@router.get("/groups/{group_id}")
def group_page(request: Request, group_id: int):
    return _page(request, "group.html")


@router.get("/groups/{group_id}/add")
def add_page(request: Request, group_id: int):
    return _page(request, "add.html")


@router.get("/health")
def health():
    if database.ping():
        return {"status": "ok", "db": "ok"}
    return JSONResponse({"status": "error", "db": "down"}, status_code=503)
