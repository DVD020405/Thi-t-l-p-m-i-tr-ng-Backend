"""Local-only DEV launcher and repeatable validation; Python 3.12+, Docker Compose v2."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import signal
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DOCKER = ROOT / "deploy/docker"
ENV_FILE = DOCKER / ".env"
BE = ROOT / "backend/trer-backend"
FE = ROOT / "frontend"
EVIDENCE = ROOT / "evidence/dev"
WINDOWS = os.name == "nt"
MVN = ["cmd", "/d", "/c", "mvnw.cmd"] if WINDOWS else ["sh", "./mvnw"]
NPM = ["cmd", "/d", "/c", "npm.cmd"] if WINDOWS else ["npm"]
COMPOSE = ["docker", "compose", "--env-file", str(ENV_FILE), "-f", str(DOCKER / "docker-compose.yml")]
SECRET_KEYS = {
    "POSTGRES_ADMIN_PASSWORD", "POSTGRES_APP_PASSWORD", "DEV_HTTP_PASSWORD",
    "MINIO_ROOT_PASSWORD", "KEYCLOAK_ADMIN_PASSWORD"
}


def run(args, cwd=ROOT, env=None, **kwargs):
    return subprocess.run(args, cwd=cwd, env=env, check=True, **kwargs)


def parse_env(path):
    entries = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or not re.fullmatch(r"[A-Z][A-Z0-9_]*", key) or key in entries:
            raise ValueError(f"Invalid or duplicate .env key: {key}")
        entries[key] = value
    return entries


def init():
    if ENV_FILE.exists():
        print("Existing local .env preserved. Never overwrite an initialized database password.")
        return
    template = (DOCKER / ".env.example").read_text(encoding="utf-8")
    lines = []
    for line in template.splitlines():
        key = line.partition("=")[0]
        if key in SECRET_KEYS:
            line = f"{key}={secrets.token_hex(24)}"
        lines.append(line)
    fd = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(lines) + "\n")
    print("Created local .env with random credentials; no values printed.")


def local_env():
    cfg = parse_env(ENV_FILE)
    for key in ("POSTGRES_DB", "POSTGRES_APP_USER", "POSTGRES_ADMIN_USER"):
        if not re.fullmatch(r"[a-z][a-z0-9_]*", cfg.get(key, "")):
            raise ValueError(f"Invalid {key}; use a local synthetic identifier")
    if cfg["POSTGRES_ADMIN_USER"] == cfg["POSTGRES_APP_USER"]:
        raise ValueError("Database admin and app role must be different")
    for key in ("POSTGRES_ADMIN_PASSWORD", "POSTGRES_APP_PASSWORD", "DEV_HTTP_PASSWORD"):
        if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", cfg.get(key, "")) or cfg[key].startswith("change-me"):
            raise ValueError(f"{key} must be a generated local password (16+ safe characters)")
    for key in ("POSTGRES_PORT", "BACKEND_PORT", "FRONTEND_PORT"):
        if not cfg.get(key, "").isdigit() or not 1024 <= int(cfg[key]) <= 65535:
            raise ValueError(f"Invalid local port: {key}")
    if len({cfg[key] for key in ("POSTGRES_PORT", "BACKEND_PORT", "FRONTEND_PORT")}) != 3:
        raise ValueError("DEV ports must be distinct")
    # Strip inherited Spring overrides, to avoid accidentally targeting another environment.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("SPRING_", "DB_", "CAMUNDA_", "FLYWAY_", "TRER_SMOKE_", "TRER_MIGRATION_"))
           and k not in {"JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "SERVER_ADDRESS", "SERVER_PORT"}}
    env.update(cfg)
    env.update({
        "DB_URL": f"jdbc:postgresql://127.0.0.1:{cfg['POSTGRES_PORT']}/{cfg['POSTGRES_DB']}",
        "DB_USERNAME": cfg["POSTGRES_APP_USER"], "DB_PASSWORD": cfg["POSTGRES_APP_PASSWORD"],
        "SPRING_PROFILES_ACTIVE": "dev", "CAMUNDA_CLIENT_ENABLED": "false", "FLYWAY_ENABLED": "true",
        "SERVER_ADDRESS": "127.0.0.1", "SERVER_PORT": cfg["BACKEND_PORT"]
    })
    return cfg, env


def db_up():
    _, env = local_env()
    run(COMPOSE + ["up", "-d", "--wait", "--wait-timeout", "180", "postgres"], env=env)
    run(COMPOSE + ["ps", "postgres"], env=env)
    # Prove app role login, not only server readiness.
    run(COMPOSE + ["exec", "-T", "postgres", "sh", "-ec",
        'PGPASSWORD="$POSTGRES_APP_PASSWORD" psql -h 127.0.0.1 -U "$POSTGRES_APP_USER" '
        '-d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -Atqc "SELECT current_user, current_database()"'], env=env)


def backend():
    _, env = local_env()
    run(MVN + ["-B", "-ntp", "spring-boot:run"], BE, env)


def fe_command(cfg):
    return NPM + ["start", "--", "--host", "127.0.0.1", "--port", cfg["FRONTEND_PORT"]]


def frontend(skip_install):
    cfg, env = local_env()
    if not skip_install:
        run(NPM + ["ci"], FE, env)
    run(fe_command(cfg), FE, env)


def http(url):
    with urlopen(url, timeout=5) as response:
        if response.status != 200:
            raise ValueError(f"{url}: HTTP {response.status}")
        return response.read().decode("utf-8")


def check():
    cfg, env = local_env()
    be = f"http://127.0.0.1:{cfg['BACKEND_PORT']}"
    fe = f"http://127.0.0.1:{cfg['FRONTEND_PORT']}"
    health = json.loads(http(be + "/actuator/health"))
    if health.get("status") != "UP":
        raise ValueError("Backend health not UP")
    html = http(fe + "/")
    if "<app-root" not in html:
        raise ValueError("Angular root not found")
    for lang in ("vi", "en"):
        if not isinstance(json.loads(http(fe + f"/assets/i18n/{lang}.json")), dict):
            raise ValueError(f"Invalid translation asset: {lang}")
    run(COMPOSE + ["exec", "-T", "postgres", "sh", "-ec",
        'PGPASSWORD="$POSTGRES_APP_PASSWORD" psql -h 127.0.0.1 -U "$POSTGRES_APP_USER" '
        '-d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -Atqc "SELECT 1 FROM flyway_schema_history LIMIT 1"'], env=env)
    print("PASS: PostgreSQL app role/Flyway history, backend health UP, frontend HTTP + i18n assets")


def migration_smoke():
    # A randomly named, disposable compose project; no use of any DEV/bank DB.
    project = "trer-smoke-" + secrets.token_hex(5)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("SPRING_", "DB_", "CAMUNDA_", "FLYWAY_", "TRER_"))}
    env.update({"TRER_SMOKE_ADMIN_PASSWORD": secrets.token_hex(24),
                "TRER_SMOKE_DB_PASSWORD": secrets.token_hex(24)})
    compose = ["docker", "compose", "-p", project, "-f", str(DOCKER / "docker-compose.smoke.yml")]
    try:
        run(compose + ["up", "-d", "--wait", "--wait-timeout", "180"], env=env)
        port = run(compose + ["port", "postgres", "5432"], env=env,
                   capture_output=True, text=True).stdout.strip().rsplit(":", 1)[-1]
        if not port.isdigit():
            raise ValueError("Could not resolve disposable PostgreSQL host port")
        env.update({"TRER_MIGRATION_SMOKE": "true",
                    "TRER_SMOKE_DB_URL": f"jdbc:postgresql://127.0.0.1:{port}/trer_migration_smoke"})
        run(MVN + ["-B", "-ntp", "-Dtest=PostgresMigrationSmokeTest", "test"], BE, env)
        print("PASS: PostgreSQL migration smoke (test-only SQL, validate, second migrate no-op)")
    finally:
        run(compose + ["down", "--volumes", "--remove-orphans"], env=env)


def stop_process(proc):
    if proc.poll() is None:
        if WINDOWS:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], check=False)
        else:
            os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            if not WINDOWS:
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
            proc.wait()


def runtime_smoke():
    """Run packaged backend and actual Angular dev server; use a fresh CI runner."""
    cfg, env = local_env()
    jars = [p for p in (BE / "target").glob("trer-backend-*.jar") if not p.name.endswith("-sources.jar")]
    if len(jars) != 1:
        raise ValueError("Run Maven verify first; expected one packaged backend jar")
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    processes = []
    try:
        db_up()
        with (EVIDENCE / "backend-runtime.log").open("w", encoding="utf-8") as be_log, (
                EVIDENCE / "frontend-runtime.log").open("w", encoding="utf-8") as fe_log:
            for command, cwd, log in [(["java", "-jar", str(jars[0])], BE, be_log),
                                      (fe_command(cfg), FE, fe_log)]:
                processes.append(subprocess.Popen(command, cwd=cwd, env=env, stdout=log,
                                                  stderr=subprocess.STDOUT, start_new_session=not WINDOWS))
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                if any(p.poll() is not None for p in processes):
                    raise RuntimeError("Runtime process exited; inspect evidence/dev runtime logs")
                try:
                    check()
                    return
                except (URLError, ValueError):
                    time.sleep(3)
            raise RuntimeError("Runtime smoke timeout; inspect evidence/dev runtime logs")
    finally:
        for proc in reversed(processes):
            stop_process(proc)
        run(COMPOSE + ["stop", "postgres"], env=env)


def verify():
    run(MVN + ["-B", "-ntp", "verify"], BE)
    run(NPM + ["ci"], FE)
    for task in ("lint", "format:check", "build", "test:ci"):
        run(NPM + ["run", task], FE)
    run([sys.executable, "scripts/contract_check.py"])
    run([sys.executable, "-m", "unittest", "discover", "-s", "scripts", "-p", "test_*.py", "-v"])
    migration_smoke()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "db-up", "backend", "frontend", "check",
                                           "verify", "migration-smoke", "runtime-smoke", "down"])
    parser.add_argument("--skip-install", action="store_true", help="frontend only: reuse installed dependencies")
    args = parser.parse_args()
    actions = {"init": init, "db-up": db_up, "backend": backend,
               "frontend": lambda: frontend(args.skip_install), "check": check, "verify": verify,
               "migration-smoke": migration_smoke, "runtime-smoke": runtime_smoke,
               "down": lambda: run(COMPOSE + ["stop", "postgres"], env=local_env()[1])}
    try:
        actions[args.command]()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"DEV command failed: {error}\n")


if __name__ == "__main__":
    main()
