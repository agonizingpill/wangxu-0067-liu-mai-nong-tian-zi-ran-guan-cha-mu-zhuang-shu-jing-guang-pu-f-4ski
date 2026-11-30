"""Expose calibrated references and fitted diameter estimates."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.calibration import ReferenceInput,add
from domain.estimates import queue,result
router=APIRouter(tags=["Reflectance interaction model"])


@router.post("/diameter-references",status_code=201)
def reference(form:ReferenceInput,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        return add(conn,form)


@router.post("/samples/{code}/estimate",status_code=202)
def fit(code:str,_actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return {"job":queue(conn,code)}


@router.get("/samples/{code}/estimate")
def read(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return result(conn,code)
