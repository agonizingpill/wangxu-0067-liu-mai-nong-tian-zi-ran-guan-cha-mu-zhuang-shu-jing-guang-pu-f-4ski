CREATE TABLE trunk_samples(code text PRIMARY KEY,stake_code text NOT NULL REFERENCES observation_stakes(code),
    stake_revision integer NOT NULL,trunk_serial text NOT NULL,measured_on date NOT NULL,bark_red float NOT NULL,bark_nir float NOT NULL,
    sample_ref text NOT NULL UNIQUE,recorded_by text NOT NULL REFERENCES users(username));
CREATE TABLE companion_samples(sample_code text PRIMARY KEY REFERENCES trunk_samples(code),
    companion_stake text NOT NULL REFERENCES observation_stakes(code),stake_revision integer NOT NULL,
    measured_on date NOT NULL,soil_reflectance float NOT NULL,canopy_fraction float NOT NULL,
    field_ref text NOT NULL UNIQUE,recorded_by text NOT NULL REFERENCES users(username));
