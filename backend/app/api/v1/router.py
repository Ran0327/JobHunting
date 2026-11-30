from fastapi import APIRouter

from app.api.v1 import (
    ai,
    applications,
    auth,
    community,
    favorites,
    files,
    imports,
    jobs,
    me,
    resumes,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(files.router)
api_router.include_router(resumes.router)
api_router.include_router(applications.router)
api_router.include_router(ai.router)
api_router.include_router(imports.router)
api_router.include_router(community.router)
api_router.include_router(jobs.router)
api_router.include_router(favorites.router)
