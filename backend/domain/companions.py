"""Require a contemporaneous neighbouring ground strip from the same field."""
from datetime import date
from math import hypot
from pydantic import BaseModel,Field
from core.errors import DomainError
from domain.stakes import Ref,stake,strip
from domain.trunks import sample


class CompanionInput(BaseModel):
    companion_stake:Ref
    measured_on:date
    soil_reflectance:float=Field(ge=0,le=1)
    canopy_fraction:float=Field(ge=0,le=1)
    field_ref:Ref


def companion(conn,code):
    row=conn.execute("SELECT * FROM companion_samples WHERE sample_code=%s",(code,)).fetchone()
    if not row:
        raise DomainError(409,"A paired neighbouring soil observation is required")
    return row


def current_pair(conn,code):
    trunk=sample(conn,code)
    main=stake(conn,trunk["stake_code"])
    strip(conn,main["strip_code"],lock=True)
    main=stake(conn,trunk["stake_code"])
    adjacent=companion(conn,code)
    second=stake(conn,adjacent["companion_stake"])
    if main["revision"]!=trunk["stake_revision"] or second["revision"]!=adjacent["stake_revision"]:
        raise DomainError(409,"An original or companion observation stake moved after recording")
    return trunk,adjacent


def capture(conn,code,form,actor):
    original=sample(conn,code)
    main=stake(conn,original["stake_code"])
    strip(conn,main["strip_code"],lock=True)
    main=stake(conn,original["stake_code"])
    next_=stake(conn,form.companion_stake)
    if main["revision"]!=original["stake_revision"]:
        raise DomainError(409,"Original observation stake has moved")
    length=hypot(main["x_m"]-next_["x_m"],main["y_m"]-next_["y_m"])
    if main["code"]==next_["code"] or main["strip_code"]!=next_["strip_code"] or not 1<=length<=15:
        raise DomainError(409,"Companion stake must be one to fifteen meters away on this strip")
    if form.measured_on!=original["measured_on"]:
        raise DomainError(409,"Paired field observations need the same survey date")
    return conn.execute("INSERT INTO companion_samples VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                        (code,next_["code"],next_["revision"],form.measured_on,form.soil_reflectance,
                         form.canopy_fraction,form.field_ref,actor)).fetchone()
