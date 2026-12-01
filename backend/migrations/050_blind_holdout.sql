-- Blind band holdout: seal both grade sets before any caliper is collected.
--
-- One observation band keeps one frozen pair of models. Reference rows that
-- share a trunk with a group sample (a moved stake still keeps the main trunk
-- serial) are left out at seal time, as are references whose provenance is
-- unclear: no trunk serial, or the same trunk serial claimed twice. Only one
-- seal exists per band, so grades can never be refreshed after calipers start.
CREATE TABLE blind_holdouts (
    strip_code text PRIMARY KEY REFERENCES observation_strips(code),
    sealed_by text NOT NULL REFERENCES users(username),
    sealed_at timestamptz NOT NULL DEFAULT now(),
    reference_codes text[] NOT NULL,
    reference_digest text NOT NULL CHECK (length(reference_digest)=64),
    with_band_model jsonb NOT NULL,
    without_band_model jsonb NOT NULL,
    voided boolean NOT NULL DEFAULT false,
    void_reason text,
    voided_by text REFERENCES users(username),
    voided_at timestamptz,
    CHECK ((voided)=(void_reason IS NOT NULL)),
    CHECK ((voided)=(voided_at IS NOT NULL)),
    CHECK ((voided)=(voided_by IS NOT NULL))
);
CREATE TABLE blind_estimates (
    sample_code text PRIMARY KEY REFERENCES trunk_samples(code),
    strip_code text NOT NULL REFERENCES blind_holdouts(strip_code),
    trunk_serial text NOT NULL,
    with_band_cm double precision NOT NULL CHECK (with_band_cm>0),
    with_band_grade text NOT NULL CHECK (with_band_grade IN ('thin','middle','wide')),
    without_band_cm double precision NOT NULL CHECK (without_band_cm>0),
    without_band_grade text NOT NULL CHECK (without_band_grade IN ('thin','middle','wide')),
    sealed_by text NOT NULL REFERENCES users(username),
    sealed_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE blind_calipers (
    sample_code text PRIMARY KEY REFERENCES blind_estimates(sample_code),
    caliper_cm double precision NOT NULL CHECK (caliper_cm>0),
    measured_by text NOT NULL REFERENCES users(username),
    measured_at timestamptz NOT NULL DEFAULT now(),
    attempts integer NOT NULL DEFAULT 1 CHECK (attempts>0)
);

-- A sealed grade set is frozen; it can never be recomputed after calipers start.
CREATE FUNCTION blind_estimates_frozen() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.sample_code<>OLD.sample_code OR NEW.strip_code<>OLD.strip_code
       OR NEW.trunk_serial<>OLD.trunk_serial
       OR NEW.with_band_cm<>OLD.with_band_cm OR NEW.with_band_grade<>OLD.with_band_grade
       OR NEW.without_band_cm<>OLD.without_band_cm OR NEW.without_band_grade<>OLD.without_band_grade
       OR NEW.sealed_by<>OLD.sealed_by OR NEW.sealed_at<>OLD.sealed_at THEN
        RAISE EXCEPTION 'Sealed blind grades are immutable';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER blind_estimates_frozen BEFORE UPDATE ON blind_estimates
    FOR EACH ROW EXECUTE FUNCTION blind_estimates_frozen();

-- Verification references now carry the trunk they came from.
ALTER TABLE verified_diameters ADD COLUMN trunk_serial text;
