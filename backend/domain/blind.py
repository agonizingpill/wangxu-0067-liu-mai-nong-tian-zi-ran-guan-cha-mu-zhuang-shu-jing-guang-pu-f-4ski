"""Seal two grade sets on a whole observation band, then collect calipers blind.

The band's current paired samples form the held-out group, one row per main
trunk: a moved stake keeps the same trunk serial, so a re-observation replaces
the stale snapshot instead of counting twice. Reference rows whose provenance
is unclear (no trunk serial, or one trunk serial claimed by two references) or
that share a trunk with a held-out sample are dropped; the remaining batch
fits one model with the neighbouring band and one without it. Both grade sets
are frozen together before any caliper is taken, and the report withholds them
until every held-out sample has a caliper.
"""
from hashlib import sha256
import json
from pydantic import BaseModel,Field
from psycopg.types.json import Jsonb
from core.errors import DomainError
from domain.calibration import BARK_FEATURES,FEATURES,all_rows
from domain.diameter_model import Grade,grade,train,predict
from domain.stakes import strip

MIN_REFERENCES=30


class CaliperInput(BaseModel):
    caliper_cm:float=Field(ge=1,le=200)


def provenance(rows):
    """Split reference rows into clear-provenance rows and those with unclear origin."""
    serials=[row["trunk_serial"] for row in rows]
    repeated={serial for serial in serials if serial is not None and serials.count(serial)>1}
    clear,unclear=[],[]
    for row in rows:
        serial=row["trunk_serial"]
        if serial is None or serial in repeated:
            unclear.append(row["code"])
        else:
            clear.append(row)
    return clear,unclear


def held_out_samples(conn,strip_code):
    """Current paired samples on this band, one per untagged main trunk.

    Both stakes must still sit at the revision that was recorded: a sample taken
    under an older stake position is stale even if the main trunk is unchanged.
    """
    return conn.execute(
        "SELECT DISTINCT ON (t.trunk_serial) t.code,t.trunk_serial,t.bark_red,t.bark_nir,"
        " c.soil_reflectance,c.canopy_fraction,c.field_ref AS side_band_ref "
        "FROM trunk_samples t JOIN companion_samples c ON c.sample_code=t.code "
        "JOIN observation_stakes s ON s.code=t.stake_code "
        "JOIN observation_stakes side ON side.code=c.companion_stake "
        "WHERE s.strip_code=%s AND t.stake_revision=s.revision AND c.stake_revision=side.revision "
        "AND t.trunk_serial NOT IN (SELECT trunk_serial FROM field_tags) "
        "ORDER BY t.trunk_serial,t.measured_on DESC,t.code",(strip_code,)).fetchall()


def split_references(conn,group_serials):
    clear,unclear=provenance(all_rows(conn))
    used,shared=[],[]
    for row in clear:
        (shared if row["trunk_serial"] in group_serials else used).append(row)
    return used,unclear,shared


def digest(rows):
    return sha256(json.dumps(rows,sort_keys=True,default=str).encode()).hexdigest()


def holdout(conn,strip_code):
    return conn.execute("SELECT * FROM blind_holdouts WHERE strip_code=%s",(strip_code,)).fetchone()


def group_context(conn,code):
    return conn.execute(
        "SELECT e.sample_code,e.strip_code,e.trunk_serial,e.with_band_cm,e.with_band_grade,"
        "e.without_band_cm,e.without_band_grade,h.voided,h.void_reason "
        "FROM blind_estimates e JOIN blind_holdouts h ON h.strip_code=e.strip_code "
        "WHERE e.sample_code=%s",(code,)).fetchone()


def seal(conn,strip_code,actor):
    strip(conn,strip_code,lock=True)
    if holdout(conn,strip_code):
        raise DomainError(409,"This observation band already sealed its blind grades")
    samples=held_out_samples(conn,strip_code)
    if not samples:
        raise DomainError(409,"The band needs current paired untagged samples to form a blind group")
    used,unclear,shared=split_references(conn,{row["trunk_serial"] for row in samples})
    if len(used)<MIN_REFERENCES:
        raise DomainError(409,"Too few verified references with clear provenance remain after excluding the blind group")
    with_band=train(used,FEATURES)
    without_band=train(used,BARK_FEATURES)
    sealed=conn.execute(
        "INSERT INTO blind_holdouts(strip_code,sealed_by,reference_codes,reference_digest,with_band_model,without_band_model) "
        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
        (strip_code,actor,[row["code"] for row in used],digest(used),
         Jsonb(with_band["detail"]),Jsonb(without_band["detail"]))).fetchone()
    for row in samples:
        with_value=predict(with_band,row,FEATURES)
        without_value=predict(without_band,row,BARK_FEATURES)
        conn.execute(
            "INSERT INTO blind_estimates(sample_code,strip_code,trunk_serial,with_band_cm,with_band_grade,"
            "without_band_cm,without_band_grade,sealed_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (row["code"],strip_code,row["trunk_serial"],with_value,grade(with_value).value,
             without_value,grade(without_value).value,actor))
    return {"status":"sealed","strip_code":strip_code,"sealed_at":sealed["sealed_at"],
            "held_out":len(samples),"references_used":len(used),
            "references_unclear":len(unclear),"references_same_trunk":len(shared)}


def collected(conn,strip_code):
    total=conn.execute("SELECT count(*) AS n FROM blind_estimates WHERE strip_code=%s",
                       (strip_code,)).fetchone()["n"]
    done=conn.execute(
        "SELECT count(*) AS n FROM blind_estimates e JOIN blind_calipers c USING(sample_code) "
        "WHERE e.strip_code=%s",(strip_code,)).fetchone()["n"]
    return done,total


def uncollected(conn,code):
    return conn.execute("SELECT 1 FROM blind_estimates e LEFT JOIN blind_calipers c USING(sample_code) "
                        "WHERE e.sample_code=%s AND c.sample_code IS NULL",(code,)).fetchone() is not None


def uncollected_any(conn,strip_code):
    return conn.execute("SELECT 1 FROM blind_estimates e LEFT JOIN blind_calipers c USING(sample_code) "
                        "WHERE e.strip_code=%s AND c.sample_code IS NULL",(strip_code,)).fetchone() is not None


def store_caliper(conn,code,caliper_cm,actor):
    """Record a measured caliper. A retry overwrites the value and bumps attempts only."""
    if conn.execute("SELECT 1 FROM blind_calipers WHERE sample_code=%s",(code,)).fetchone():
        return conn.execute("UPDATE blind_calipers SET caliper_cm=%s,measured_by=%s,measured_at=now(),"
                            "attempts=attempts+1 WHERE sample_code=%s RETURNING *",
                            (caliper_cm,actor,code)).fetchone()
    return conn.execute("INSERT INTO blind_calipers(sample_code,caliper_cm,measured_by) VALUES (%s,%s,%s) "
                        "RETURNING *",(code,caliper_cm,actor)).fetchone()


def record_caliper(conn,code,caliper_cm,actor):
    context=group_context(conn,code)
    if not context:
        raise DomainError(409,"Sample is not held out in a sealed blind band")
    if context["voided"]:
        raise DomainError(409,"The blind test for this band was voided")
    row=store_caliper(conn,code,caliper_cm,actor)
    done,total=collected(conn,context["strip_code"])
    return {"sample_code":code,"caliper_cm":row["caliper_cm"],"attempts":row["attempts"],
            "collected":done,"total":total,"status":"complete" if done>=total else "collecting"}


def void(conn,strip_code,reason,actor):
    conn.execute("UPDATE blind_holdouts SET voided=true,void_reason=%s,voided_by=%s,voided_at=now() "
                 "WHERE strip_code=%s AND NOT voided",(reason,actor,strip_code))


def report(conn,strip_code):
    row=holdout(conn,strip_code)
    if not row:
        raise DomainError(404,"No sealed blind test on this observation band")
    done,total=collected(conn,strip_code)
    base={"strip_code":strip_code,"sealed_at":row["sealed_at"],"total":total,"collected":done,
          "references_used":len(row["reference_codes"]),"training_digest":row["reference_digest"]}
    if row["voided"]:
        return {**base,"status":"voided","void_reason":row["void_reason"],"voided_at":row["voided_at"]}
    if done<total:
        left=conn.execute("SELECT e.sample_code FROM blind_estimates e LEFT JOIN blind_calipers c USING(sample_code) "
                          "WHERE e.strip_code=%s AND c.sample_code IS NULL ORDER BY e.sample_code",
                          (strip_code,)).fetchall()
        return {**base,"status":"collecting","remaining":[item["sample_code"] for item in left]}
    rows=conn.execute(
        "SELECT e.*,c.caliper_cm,c.measured_by,c.attempts,c.measured_at FROM blind_estimates e "
        "JOIN blind_calipers c USING(sample_code) WHERE e.strip_code=%s ORDER BY e.sample_code",
        (strip_code,)).fetchall()
    per=[{"sample_code":item["sample_code"],"trunk_serial":item["trunk_serial"],
          "with_band_cm":item["with_band_cm"],"with_band_grade":item["with_band_grade"],
          "without_band_cm":item["without_band_cm"],"without_band_grade":item["without_band_grade"],
          "caliper_cm":item["caliper_cm"],"caliper_grade":grade(item["caliper_cm"]).value,
          "with_band_hit":Grade(item["with_band_grade"])==grade(item["caliper_cm"]),
          "without_band_hit":Grade(item["without_band_grade"])==grade(item["caliper_cm"]),
          "attempts":item["attempts"],"measured_by":item["measured_by"],"measured_at":item["measured_at"]}
         for item in rows]
    with_hits=sum(1 for item in per if item["with_band_hit"])
    without_hits=sum(1 for item in per if item["without_band_hit"])
    return {**base,"status":"valid","sample_count":len(per),
            "with_band_hits":with_hits,"with_band_hit_rate":with_hits/len(per),
            "without_band_hits":without_hits,"without_band_hit_rate":without_hits/len(per),
            "per_sample":per}
