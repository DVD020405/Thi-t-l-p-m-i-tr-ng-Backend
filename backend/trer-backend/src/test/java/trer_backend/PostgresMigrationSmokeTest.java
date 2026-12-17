package trer_backend;

import javax.sql.DataSource;

import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

@EnabledIfEnvironmentVariable(named = "TRER_MIGRATION_SMOKE", matches = "true")
@SpringBootTest(properties = {
        "spring.datasource.username=trer_smoke_app",
        "spring.datasource.password=${TRER_SMOKE_DB_PASSWORD}",
        "spring.flyway.enabled=true",
        "spring.flyway.locations=classpath:db/migration,classpath:db/smoke",
        "camunda.client.enabled=false",
        "logging.level.org.springframework.boot.security.autoconfigure.UserDetailsServiceAutoConfiguration=ERROR",
        "logging.level.org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration=ERROR"
})
class PostgresMigrationSmokeTest {

    @DynamicPropertySource
    static void requireDisposableLocalDatabase(DynamicPropertyRegistry registry) {
        String url = System.getenv("TRER_SMOKE_DB_URL");
        if (url == null || !url.matches("jdbc:postgresql://127\\.0\\.0\\.1:[0-9]+/trer_migration_smoke")) {
            throw new IllegalArgumentException("Migration smoke requires disposable loopback PostgreSQL");
        }
        registry.add("spring.datasource.url", () -> url);
    }

    @Autowired
    private DataSource dataSource;

    @Autowired
    private Flyway flyway;

    @Test
    void appliesAndValidatesMigrationOnPostgresAsApplicationRole() {
        JdbcTemplate jdbc = new JdbcTemplate(dataSource);
        assertEquals("trer_migration_smoke", jdbc.queryForObject("SELECT current_database()", String.class));
        assertEquals("trer_smoke_app", jdbc.queryForObject("SELECT current_user", String.class));
        assertEquals("SYNTHETIC_DEV_ONLY", jdbc.queryForObject(
                "SELECT marker FROM dev_migration_smoke WHERE id = 1", String.class));
        assertEquals(1, jdbc.queryForObject(
                "SELECT count(*) FROM flyway_schema_history WHERE version = '999999' AND success", Integer.class));
        assertTrue(flyway.validateWithResult().validationSuccessful);
        assertEquals(0, flyway.migrate().migrationsExecuted);
    }
}
