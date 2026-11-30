CREATE TABLE observation_strips(code text PRIMARY KEY,title text NOT NULL);
CREATE TABLE observation_stakes(code text PRIMARY KEY, strip_code text NOT NULL REFERENCES observation_strips(code),
    x_m float NOT NULL,y_m float NOT NULL,revision integer NOT NULL DEFAULT 1 CHECK(revision>0));
CREATE TABLE stake_moves(stake_code text REFERENCES observation_stakes(code),revision integer NOT NULL,
    before_x float NOT NULL,before_y float NOT NULL,after_x float NOT NULL,after_y float NOT NULL,
    memo text NOT NULL, moved_by text NOT NULL REFERENCES users(username), moved_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(stake_code,revision));
