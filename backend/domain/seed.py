"""Seed North Field observation stakes and continuously measured synthetic trees."""
from random import Random


def seed(conn):
    conn.execute("INSERT INTO observation_strips VALUES ('STRIP-NORTH','北埂观察带') ON CONFLICT DO NOTHING")
    conn.execute("INSERT INTO observation_stakes(code,strip_code,x_m,y_m) VALUES ('STAKE-N1','STRIP-NORTH',0,0),"
                 "('STAKE-N2','STRIP-NORTH',4,0),('STAKE-N3','STRIP-NORTH',25,2) ON CONFLICT DO NOTHING")
    rng=Random(6719)
    examples=[]
    for i in range(80):
        red,nir,soil,canopy=(rng.uniform(.05,.95) for _ in range(4))
        diameter=8+18*nir-4*red+12*nir*soil+2*canopy+rng.uniform(-.4,.4)
        code=f"TREE-REF-{i:03}"
        examples.append((code,red,nir,soil,canopy,diameter,code))
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO verified_diameters VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",examples)
