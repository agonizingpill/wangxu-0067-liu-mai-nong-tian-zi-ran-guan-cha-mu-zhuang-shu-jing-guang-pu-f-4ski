CREATE TABLE field_tags(tag_no text PRIMARY KEY,sample_code text NOT NULL UNIQUE REFERENCES fitted_diameters(sample_code),
    trunk_serial text NOT NULL UNIQUE, caliper_cm float NOT NULL CHECK(caliper_cm>0),assigned_grade text NOT NULL,
    certified_by text NOT NULL REFERENCES users(username),signed_at timestamptz NOT NULL DEFAULT now(),evidence jsonb NOT NULL);
