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

Backend code in `backend/app/` is organized by technical responsibility:
`api/` contains HTTP routers, dependencies, and cookie handling; `schemas/`
contains API request models; `services/` contains business operations;
`repositories/` contains SQLite access; `models/` contains domain types;
`core/` contains configuration and security helpers; and `utils/` contains
general validation helpers. Services coordinate transactions spanning
repository operations. The application and local account CLI entry points
remain at the package root.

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

Database initialization lazily upgrades version 1 to version 2 and installs
the shared grade and subject catalog in a transaction; existing accounts and
sessions are preserved. Before upgrading, make a private, consistent SQLite
backup (for example, using SQLite's backup API, or after stopping all database
writers). To return to code that only supports version 1, stop the application
and restore the pre-upgrade backup. Restoring it discards account and session
changes made since that backup.

### Authentication API

The frontend and API must use the same public origin. In the default development
setup, Vite proxies `/api` and the backend accepts `http://127.0.0.1:5173` as
the public origin. Set `OOPSBOOK_PUBLIC_ORIGIN` to the exact browser origin when
using another address. Non-loopback origins must use HTTPS. HTTPS origins
automatically use Secure cookies; loopback HTTP is for local development only.

The following endpoints use JSON and return the current account's ID, email,
and role where applicable:

- `POST /api/auth/register`: accepts `email`, `password`, and `role`
  (`parent` or `student`); creates an account and signs it in.
- `POST /api/auth/login`: accepts `email` and `password`; signs in.
- `POST /api/auth/session`: accepts `{}`; checks and renews the current session.
- `POST /api/auth/logout`: accepts `{}`; revokes the current session.

Each request must include the configured `Origin` header and
`Content-Type: application/json`. Browser requests through Vite provide the
origin automatically. Session cookies are HttpOnly and SameSite=Strict; keep
them private and do not place them in URLs or browser storage. Sessions expire
after 30 days of inactivity or 180 days total, whichever comes first.

Registration is open to anyone who can reach the application. Email addresses
are normalized case-insensitively and checked for syntax and uniqueness, but
not verified; no email is sent. Passwords must contain 8-128 characters.
An incorrect email or password returns a generic login error. A duplicate
registration returns HTTP 409, invalid registration HTTP 422, and an
unauthenticated session check HTTP 401. Keep the configured database and its
backups private.

### Catalog API

`GET /api/catalog` requires a valid session cookie for any account role and returns a JSON object
with a `grades` array ordered by grade number. Each grade has a `number` and a
`subjects` array of stable subject codes, for example
`{"number":1,"subjects":["chinese","english","math"]}`. The catalog is shared
across accounts and cannot be edited through the API. A missing, expired, or
revoked session returns HTTP 401. Reading the catalog does not renew a session;
the frontend uses the protected session endpoint for renewal.

### Local account operations

Only a trusted person with access to the server and configured database can
run these commands. The administrator role permits access to the system
administration interface but does not grant access to other accounts' data.

From `backend/`, using the same `OOPSBOOK_DATABASE_PATH` as the service:

```sh
.venv/bin/python -m app.account_admin assign-admin user@example.com
.venv/bin/python -m app.account_admin reset-password user@example.com
```

Replace the example address with the account's email. Reset requires an
interactive terminal and prompts twice without echoing the password; do not
put passwords in command arguments or shell history. Reset revokes every
existing session for the account. The commands report an error and exit
nonzero if the account is missing or the operation fails. Since emails are
unverified, a mistyped address may make an account difficult to identify.
Restrict server and database access accordingly.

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

Start the backend separately using the command above. During development, Vite
proxies `/api` requests to `http://127.0.0.1:8000`. All signed-in roles can
use `/practice`. Only administrators can enter `/admin`; parents and students
who visit it directly see an access-denied message. Administrators can use
both areas. Both entry pages display whether the backend service responds. An
unavailable backend prevents the application from confirming the login
session. Health status does not check the database.

The current administration page contains only shared catalog and service
status information. Frontend route restrictions do not protect server-side
operations; any future privileged API must enforce administrator authorization
on the server.

## Local-network HTTPS deployment

The loopback development servers are not a LAN deployment. For other devices,
serve the built frontend and API through one HTTPS origin using a trusted
reverse proxy. The following example uses Caddy, which must be installed
separately. Replace the sample address, paths, and port with values for your
network; allow the chosen port only on the intended local network.

1. Build the frontend with `make build`.
2. Obtain a certificate whose subject alternative name includes the chosen
   address, and ensure each client trusts its issuing local CA. For example,
   an operator can use `mkcert -install` and `mkcert` to issue a certificate
   for that address; other devices must trust the same public CA certificate.
   Never distribute the CA private key. Store the server private key where
   only the proxy operator can read it.
3. Start the backend bound to loopback with the exact browser origin:

   ```sh
   cd backend
   OOPSBOOK_PUBLIC_ORIGIN=https://192.168.1.10:8443 \
     .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

4. Configure Caddy with a file such as the following, replacing the IP,
   certificate, key, and absolute frontend path:

   ```caddyfile
   {
       admin off
       auto_https disable_redirects
   }
   https://192.168.1.10:8443 {
       bind 192.168.1.10
       tls "/secure/path/cert.pem" "/secure/path/key.pem"
       handle /api/* {
           reverse_proxy 127.0.0.1:8000
       }
       handle {
           root * "/absolute/path/to/oopsbook/frontend/dist"
           try_files {path} /index.html
           file_server
       }
   }
   ```

5. Run `caddy run --config /path/to/Caddyfile --adapter caddyfile` and open the
   same configured HTTPS origin on a client that trusts the certificate.
   Verify registration, login, practice access, and administrator access to
   the administration entry point. Do not bypass certificate warnings or use
   plain HTTP on the LAN.

The origin controls CSRF checks and Secure cookies; it must exactly match the
URL in the browser, including scheme and port. The backend remains accessible
only on loopback; Caddy binds to the chosen LAN address. Anyone who can reach
the proxy can register, so do not expose it to the public Internet without
revisiting abuse protection and access policy.

Before upgrading, use SQLite's backup API to create a consistent backup of the
configured database and protect the backup like the original. For rollback,
stop the services, keep a separate copy of the current database, and restore
the previous application and, if needed, the backup. Restoring an older backup
loses accounts and sessions created after that backup.
