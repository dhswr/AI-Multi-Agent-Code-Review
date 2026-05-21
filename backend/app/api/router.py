from fastapi import APIRouter

from app.api import webhooks, projects, reviews, dashboard

api_router = APIRouter(prefix="/api")

api_router.include_router(webhooks.router, tags=["webhooks"])
api_router.include_router(projects.router, tags=["projects"])
api_router.include_router(reviews.router, tags=["reviews"])
api_router.include_router(dashboard.router, tags=["dashboard"])
