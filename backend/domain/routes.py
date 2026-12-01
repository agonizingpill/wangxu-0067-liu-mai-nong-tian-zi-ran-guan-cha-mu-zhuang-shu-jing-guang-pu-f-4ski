"""Mount physical stakes, paired observations, estimates and archival tags."""
from fastapi import APIRouter
from domain import blind_routes,estimate_routes,stake_routes,survey_routes,tag_routes
router=APIRouter()
for section in (stake_routes,survey_routes,estimate_routes,tag_routes,blind_routes):
    router.include_router(section.router)
