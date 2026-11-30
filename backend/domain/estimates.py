"""Estimate a tree class from the paired field capture while preserving source identity."""
from psycopg.types.json import Jsonb
from core.errors import DomainError
from core.jobs import enqueue
from domain.calibration import history
from domain.companions import current_pair
from domain.diameter_model import estimate


def result(conn,code,*,required=True):
    row=conn.execute("SELECT * FROM fitted_diameters WHERE sample_code=%s",(code,)).fetchone()
    if required and not row:
        raise DomainError(409,"Paired sample must have a fitted diameter")
    return row


def queue(conn,code):
    current_pair(conn,code)
    return enqueue(conn,"estimate_diameter",{"code":code})


def calculate(conn,code):
    original,adjacent=current_pair(conn,code)
    before=result(conn,code,required=False)
    if before:
        return before
    rows,digest=history(conn)
    diameter,group,metrics=estimate({**original,**adjacent},rows)
    return conn.execute("INSERT INTO fitted_diameters VALUES (%s,%s,%s,%s,%s) RETURNING *",
                        (code,diameter,group.value,digest,Jsonb(metrics))).fetchone()
