# OopsBook

## Common development commands

On macOS and Linux, install Make and the prerequisites listed below, then run `make setup`
from the repository root. Start the services in separate terminals with
`make backend` and `make frontend`. Use `make help` to list all commands.

- `make test`: run backend and frontend tests.
- `make coverage`: run tests and write HTML reports to `backend/htmlcov/` and
  `frontend/coverage/`, as well as a terminal summary.
- `make lint`: check backend and frontend code.
- `make build`: build the frontend.
- `make check`: run tests, lint, and the frontend build.
- `make clean`: remove build, coverage, and tool cache outputs; it does not
  remove the database or installed dependencies.

The commands below are the underlying alternatives when running a single
service or check manually.

## Backend

Requires Python 3.10 or later.

```sh
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, check `http://127.0.0.1:8000/api/health` or open the API documentation at `http://127.0.0.1:8000/docs`. The health endpoint reports only whether the service responds; it does not check database readiness.

Run backend tests from `backend/`:

```sh
.venv/bin/python -m pytest -q
```

The database connection defaults to `backend/data/oopsbook.sqlite3`. Set `OOPSBOOK_DATABASE_PATH` to use another file. The database is created only when the connection is explicitly opened, not on application startup or health checks. Local database files in the default data directory are not tracked by Git.

## Frontend

Requires npm and Node.js 22.22.2 or later in the 22.x series, 24.15.0 or later in the 24.x series, or 26 or later.

```sh
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173/`. Run the following from `frontend/`:

```sh
npm test
npm run lint
npm run build
```

Start the backend separately using the command above. During development, Vite proxies `/api` requests to `http://127.0.0.1:8000`; both entry pages display whether the backend service responds. Stop the backend and refresh either page to see the unconfirmed status. This status does not check the database.
