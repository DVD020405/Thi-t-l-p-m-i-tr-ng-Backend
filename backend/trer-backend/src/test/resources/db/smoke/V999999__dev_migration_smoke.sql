-- TEST ONLY. Never packaged inside the backend application JAR.
CREATE TABLE dev_migration_smoke (
    id INTEGER PRIMARY KEY,
    marker VARCHAR(64) NOT NULL
);
INSERT INTO dev_migration_smoke (id, marker) VALUES (1, 'SYNTHETIC_DEV_ONLY');
