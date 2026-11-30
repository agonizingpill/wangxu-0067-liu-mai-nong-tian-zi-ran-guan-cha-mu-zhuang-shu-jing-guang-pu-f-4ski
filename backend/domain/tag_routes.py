"""Expose independent tag assignment and field archive records."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.tags import TagInput,certify,tag
router=APIRouter(tags=["Signed trunk tags"])


@router.post("/samples/{code}/tag",status_code=201)
def sign(code:str,body:TagInput,actor=Depends(allow("admin"))):
    with transaction() as conn:
        return certify(conn,code,body,actor["username"])


@router.get("/field-tags/{code}")
def read(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return tag(conn,code)
