from fastapi import APIRouter

from app.api.v1 import (
    ai,
    applications,
    auth,
    browser_collect,
    community,
    favorites,
    files,
    interview,
    jobs,
    me,
    resumes,
    todos,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(files.router)
api_router.include_router(resumes.router)
api_router.include_router(applications.router)
api_router.include_router(ai.router)
api_router.include_router(community.router)
api_router.include_router(jobs.router)
api_router.include_router(browser_collect.router)
api_router.include_router(interview.router)
api_router.include_router(favorites.router)
api_router.include_router(todos.router)
