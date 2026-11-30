"""Store independent measured trunk diameter reference rows."""
from hashlib import sha256
import json
from pydantic import BaseModel,Field
from core.errors import DomainError
from domain.stakes import Ref
FEATURES=("bark_red","bark_nir","soil_reflectance","canopy_fraction")


class ReferenceInput(BaseModel):
    code:Ref
    bark_red:float=Field(ge=0,le=1)
    bark_nir:float=Field(ge=0,le=1)
    soil_reflectance:float=Field(ge=0,le=1)
    canopy_fraction:float=Field(ge=0,le=1)
    diameter_cm:float=Field(ge=1,le=200)


def add(conn,form):
    return conn.execute("INSERT INTO verified_diameters VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
                        (form.code,*(getattr(form,key) for key in FEATURES),form.diameter_cm)).fetchone()


def history(conn):
    rows=conn.execute("SELECT * FROM verified_diameters ORDER BY code").fetchall()
    if len(rows)<30:
        raise DomainError(409,"Thirty verified diameter references are required")
    return rows,sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
