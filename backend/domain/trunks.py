"""Capture non-destructive optical observations at their original stake."""
from datetime import date
from pydantic import BaseModel,Field
from core.errors import DomainError
from domain.stakes import Ref,stake,strip


class TrunkInput(BaseModel):
    code:Ref
    trunk_serial:Ref
    measured_on:date
    bark_red:float=Field(ge=0,le=1)
    bark_nir:float=Field(ge=0,le=1)
    sample_ref:Ref


def sample(conn,code):
    row=conn.execute("SELECT * FROM trunk_samples WHERE code=%s",(code,)).fetchone()
    if not row:
        raise DomainError(404,"Optical trunk sample not found")
    return row


def capture(conn,code,form,actor):
    physical=stake(conn,code)
    strip(conn,physical["strip_code"],lock=True)
    physical=stake(conn,code)
    today=conn.execute("SELECT current_date AS day").fetchone()["day"]
    if form.measured_on>today:
        raise DomainError(422,"An optical observation cannot be in the future")
    return conn.execute("INSERT INTO trunk_samples VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                        (form.code,code,physical["revision"],form.trunk_serial,form.measured_on,
                         form.bark_red,form.bark_nir,form.sample_ref,actor)).fetchone()
