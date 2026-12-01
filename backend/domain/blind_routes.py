"""Expose sealed blind grade sets and blind caliper collection."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain import blind
router=APIRouter(tags=["Blind band holdout"])


@router.post("/strips/{code}/blind",status_code=201)
def seal(code:str,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return blind.seal(conn,code,actor["username"])


@router.post("/samples/{code}/blind-caliper",status_code=201)
def caliper(code:str,body:blind.CaliperInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return blind.record_caliper(conn,code,body.caliper_cm,actor["username"])


@router.get("/strips/{code}/blind")
def report(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return blind.report(conn,code)
