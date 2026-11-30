"""Expose original and companion field observations."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain import companions,trunks
router=APIRouter(tags=["Paired optical survey"])


@router.post("/stakes/{code}/samples",status_code=201)
def observe(code:str,body:trunks.TrunkInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return trunks.capture(conn,code,body,actor["username"])


@router.get("/samples/{code}")
def find(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return trunks.sample(conn,code)


@router.post("/samples/{code}/companion",status_code=201)
def pair(code:str,body:companions.CompanionInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return companions.capture(conn,code,body,actor["username"])


@router.get("/samples/{code}/companion")
def adjacent(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return companions.companion(conn,code)
