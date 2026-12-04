# CoverageSignal AI — local quick start

Run from `/home/bsen/hlth/cipprojs/cvrg`. Only synthetic data is supported.

```bash
uv sync --locked --group dev
```

The private `.env` already contains local demo configuration. For a new environment, copy `.env.example` and fill in a PostgreSQL URL and a strong ADMIN_API_KEY. Never commit keys. AI keys are optional for mock mode.

Apply reviewed migrations explicitly (the server never does this):

```bash
uv run python -m scripts.migrate_database
# New empty database only:
uv run python -m scripts.seed_database
```

Start the API in your terminal:

```bash
JEV_MODE=deterministic_mock OPENAI_MODE=deterministic_mock \
  uv run uvicorn app.main:app --no-access-log --host 127.0.0.1 --port 8004
```

Open **http://127.0.0.1:8004/docs**. Health reports `stage: 4`. `/ready` checks database migrations and the 32-case seed. Use Ctrl+C to stop your server. A previously running API must be restarted to load new code or `.env` changes.

Full tests and six scenarios (a separate disposable test DB is used):

```bash
export TEST_DATABASE_URL='postgresql+psycopg:///postgres?host=/tmp/cvrg-stage2-socket&port=55439'
uv run pytest -q
uv run python -m scripts.demonstrate_stage4 --approve-demo-rule
```

This URL is for the isolated peer-authenticated local PostgreSQL test instance created for this project, not `bps_database`. Tests do not load TEST_DATABASE_URL from `.env`. The local /tmp cluster must be running; see [README](coverage_signal_application_readme.md#database-setup).

In Swagger, protected actions have an X-Admin-Key field: enter your private `.env` ADMIN_API_KEY there. Curl does not read `.env`; export that key in your shell before using the [six curl scenarios](scenarios.md). Never embed admin/provider keys in frontend code.

Jev evaluation:

```bash
uv run python -m scripts.evaluate_jev
# Explicit opt-in to real Jev calls on 18 fictional examples:
uv run python -m scripts.evaluate_jev --live
```

Mock mode never claims AI results. For live workflows, configure valid TYPESAFE_API_KEY/OPENAI_API_KEY and explicitly select JEV_MODE=live/OPENAI_MODE=live; live assessments require the admin header.

Supabase and Render are not deployed. Review [deployment steps](deployment.md) before applying shared-database migrations. No changes to `risk` or `cvrgweb` are needed for local backend testing.
