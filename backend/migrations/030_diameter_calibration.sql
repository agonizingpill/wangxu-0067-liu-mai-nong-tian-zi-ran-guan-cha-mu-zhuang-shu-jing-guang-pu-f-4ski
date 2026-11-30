CREATE TABLE verified_diameters(code text PRIMARY KEY,bark_red float NOT NULL,bark_nir float NOT NULL,
    soil_reflectance float NOT NULL,canopy_fraction float NOT NULL,diameter_cm float NOT NULL CHECK(diameter_cm>0));
CREATE TABLE fitted_diameters(sample_code text PRIMARY KEY REFERENCES trunk_samples(code),predicted_cm float NOT NULL CHECK(predicted_cm>0),
    grade text NOT NULL CHECK(grade IN ('thin','middle','wide')),training_digest text NOT NULL CHECK(length(training_digest)=64),model jsonb NOT NULL);
