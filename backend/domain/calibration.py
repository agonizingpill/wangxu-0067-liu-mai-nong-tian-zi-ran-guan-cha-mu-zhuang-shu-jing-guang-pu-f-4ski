"""Store independent measured trunk diameter reference rows."""
from hashlib import sha256
import json
from pydantic import BaseModel,Field
from core.errors import DomainError
from domain.stakes import Ref
FEATURES=("bark_red","bark_nir","soil_reflectance","canopy_fraction")
BARK_FEATURES=("bark_red","bark_nir")


class ReferenceInput(BaseModel):
    code:Ref
    trunk_serial:Ref|None=None
    bark_red:float=Field(ge=0,le=1)
    bark_nir:float=Field(ge=0,le=1)
    soil_reflectance:float=Field(ge=0,le=1)
    canopy_fraction:float=Field(ge=0,le=1)
    diameter_cm:float=Field(ge=1,le=200)


def add(conn,form):
    return conn.execute("INSERT INTO verified_diameters VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                        (form.code,*(getattr(form,key) for key in FEATURES),form.diameter_cm,
                         form.trunk_serial)).fetchone()


def all_rows(conn):
    return conn.execute("SELECT * FROM verified_diameters ORDER BY code").fetchall()


def history(conn):
    rows=all_rows(conn)
    if len(rows)<30:
        raise DomainError(409,"Thirty verified diameter references are required")
    return rows,sha256(json.dumps(rows,sort_keys=True,default=str).encode()).hexdigest()
