"""Manage one observation strip's physical stake positions and relocation journal."""
from typing import Annotated
from pydantic import BaseModel,Field,StringConstraints
from core.errors import DomainError
Ref=Annotated[str,StringConstraints(strip_whitespace=True,pattern=r"^[A-Z0-9-]{3,34}$")]


class StripInput(BaseModel):
    code:Ref
    title:str=Field(min_length=3,max_length=96)


class Position(BaseModel):
    x_m:float=Field(ge=0,le=1000)
    y_m:float=Field(ge=0,le=1000)


class StakeInput(Position):
    code:Ref


class MoveInput(Position):
    memo:str=Field(min_length=8,max_length=200)


def strip(conn,code,*,lock=False):
    q="SELECT * FROM observation_strips WHERE code=%s"
    row=conn.execute(q+(" FOR UPDATE" if lock else ""),(code,)).fetchone()
    if not row:
        raise DomainError(404,"Observation strip not found")
    return row


def stake(conn,code):
    row=conn.execute("SELECT * FROM observation_stakes WHERE code=%s",(code,)).fetchone()
    if not row:
        raise DomainError(404,"Physical observation stake not found")
    return row


def move(conn,code,body,actor):
    target=stake(conn,code)
    strip(conn,target["strip_code"],lock=True)
    target=stake(conn,code)
    if (body.x_m,body.y_m)==(target["x_m"],target["y_m"]):
        raise DomainError(409,"Relocation must change the measured position")
    revision=target["revision"]+1
    conn.execute("INSERT INTO stake_moves(stake_code,revision,before_x,before_y,after_x,after_y,memo,moved_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                 (code,revision,target["x_m"],target["y_m"],body.x_m,body.y_m,body.memo,actor))
    return conn.execute("UPDATE observation_stakes SET x_m=%s,y_m=%s,revision=%s WHERE code=%s RETURNING *",
                        (body.x_m,body.y_m,revision,code)).fetchone()
