"""Expose observation strip inventory and staked position revisions."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.stakes import MoveInput,StakeInput,StripInput,move,stake,strip
router=APIRouter(tags=["Field stakes"])


@router.post("/strips",status_code=201)
def register(body:StripInput,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        return conn.execute("INSERT INTO observation_strips VALUES (%s,%s) RETURNING *",(body.code,body.title)).fetchone()


@router.post("/strips/{code}/stakes",status_code=201)
def plant(code:str,body:StakeInput,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        strip(conn,code,lock=True)
        return conn.execute("INSERT INTO observation_stakes(code,strip_code,x_m,y_m) VALUES (%s,%s,%s,%s) RETURNING *",
                            (body.code,code,body.x_m,body.y_m)).fetchone()


@router.get("/stakes/{code}")
def inspect(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return {**stake(conn,code),"moves":conn.execute(
            "SELECT * FROM stake_moves WHERE stake_code=%s ORDER BY revision",(code,)).fetchall()}


@router.post("/stakes/{code}/moves",status_code=201)
def relocate(code:str,body:MoveInput,actor=Depends(allow("admin"))):
    with transaction() as conn:
        return move(conn,code,body,actor["username"])
