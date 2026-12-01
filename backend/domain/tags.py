"""Confirm an exclusive physical trunk tag from dual field observations."""
from pydantic import BaseModel,Field
from psycopg.types.json import Jsonb
from core.errors import DomainError
from domain import blind
from domain.companions import current_pair
from domain.diameter_model import grade
from domain.estimates import result
from domain.stakes import Ref


class TagInput(BaseModel):
    tag_no:Ref
    trunk_serial:Ref
    caliper_cm:float=Field(ge=1,le=200)


def tag(conn,code):
    row=conn.execute("SELECT * FROM field_tags WHERE tag_no=%s",(code,)).fetchone()
    if not row:
        raise DomainError(404,"No assigned field tag with that number")
    return row


def certify(conn,code,body,actor):
    original,adjacent=current_pair(conn,code)
    predictive=result(conn,code)
    if body.trunk_serial!=original["trunk_serial"]:
        raise DomainError(409,"Caliper and optical records need the same trunk serial")
    if conn.execute("SELECT 1 FROM field_tags WHERE trunk_serial=%s",(body.trunk_serial,)).fetchone():
        raise DomainError(409,"The same main trunk is already archived")
    if actor in {original["recorded_by"],adjacent["recorded_by"]}:
        raise DomainError(409,"An independent tag witness is required")

    context=blind.group_context(conn,code)
    open_group=bool(context) and not context["voided"] and blind.uncollected_any(conn,context["strip_code"])
    # Tagging a group sample while its band still owes calipers exposes the sample
    # before the blind test is closed, so it voids the test. The one exception is
    # submitting the tag together with the group's last caliper: then this very
    # caliper closes the group and every measurement stays blind.
    closes_group=open_group and blind.uncollected(conn,code)
    if closes_group:
        blind.store_caliper(conn,code,body.caliper_cm,actor)

    # Ordinary tagging is unchanged: the model grade must agree with the caliper.
    if grade(body.caliper_cm)!=predictive["grade"] or abs(body.caliper_cm-predictive["predicted_cm"])>3.5:
        raise DomainError(409,"Caliper witness disagrees with the estimated label")
    proof={"optical_ref":original["sample_ref"],"side_band_ref":adjacent["field_ref"],
           "main_stake_revision":original["stake_revision"],"companion_stake_revision":adjacent["stake_revision"],
           "training_digest":predictive["training_digest"],
           "blind_caliper":closes_group}
    row=conn.execute("INSERT INTO field_tags(tag_no,sample_code,trunk_serial,caliper_cm,assigned_grade,certified_by,evidence) "
                     "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                     (body.tag_no,code,body.trunk_serial,body.caliper_cm,predictive["grade"],actor,Jsonb(proof))).fetchone()

    if open_group:
        done,total=blind.collected(conn,context["strip_code"])
        if done<total:
            blind.void(conn,context["strip_code"],"A group sample was tagged before its caliper was collected",actor)
    return row
