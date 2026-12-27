"""Quitting, the application's own window and the check whether 3D Butler is running."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.background import BackgroundTask

from .. import __version__
from .context import WebDep

router = APIRouter()


@router.post("/quit")
def quit_app(request: Request, web: WebDep):
    """SPEC-016 LCH-08, AC-8: the page is sent first, then the server stops (RUN-06)."""
    stop = web.app.state.quit
    return web.templates.TemplateResponse(request, "stopped.html", {"appearance": web.appearance()},
                                          background=BackgroundTask(stop) if stop else None)


@router.get("/quit/question")
def quit_question(web: WebDep):
    """ADD-28 (Q-425): asked when the user quits, since an open page does not know about the import."""
    question = "An import is running. Quit anyway?" if web.state.import_running() else "Quit 3D Butler?"
    return JSONResponse({"question": question})


@router.post("/api/window/front")
def window_front(web: WebDep):
    """SPEC-039 WIN-02: a second start asks this instance to bring its window to the front. The answer says
    whether there is a window that has loaded its page (decisions for 10b)."""
    front = web.app.state.window_front
    shown = bool(front()) if front is not None else False
    return JSONResponse({"window": shown}, headers={"Cache-Control": "no-store"})


@router.get("/api/health")
def health(web: WebDep):
    return JSONResponse({"app": "3dbutler", "version": __version__, "instance": web.instance},
                        headers={"Cache-Control": "no-store"})
