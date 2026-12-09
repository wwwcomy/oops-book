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

Database initialization lazily upgrades version 1 or 2 to version 3 in a
transaction, preserving the shared catalog, accounts, and sessions. Before
upgrading, make a private, consistent SQLite backup (for example, using
SQLite's backup API, or after stopping all database writers). To return to code
that only supports an older schema, stop the application and restore the
pre-upgrade backup. Restoring it discards data changes made since that backup.

The mistake schema retains logically deleted records rather than physically
erasing them, including after the recycle period expires. Protect the database
and its backups accordingly; local database access can reveal retained data.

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

### Mistake API

All mistake endpoints require a valid session and operate only on that
account's records, including for administrators. Reads do not renew the
session. Mutations require the configured `Origin` and
`Content-Type: application/json`; send `{}` for actions without other input.

- `GET /api/mistakes?grade_number=1&subject_code=math`: list active records
  for a classification. Each summary contains `id`, `grade_number`,
  `subject_code`, `question`, `question_type`, and `deleted_at` (null for
  active records); answers are omitted.
- `GET /api/mistakes/{id}`: return an active record with its content.
- `POST /api/mistakes`: create a record; returns the detail with HTTP 201.
- `PUT /api/mistakes/{id}`: replace the record's editable fields.
- `POST /api/mistakes/{id}/recycle`: move an active record to the bin.
- `GET /api/mistakes/recycle-bin`: list the current account's unexpired
  recycled summaries, with `deleted_at` as Unix seconds.
- `POST /api/mistakes/{id}/restore`: restore a recycled record.
- `POST /api/mistakes/{id}/permanent-delete`: permanently delete a recycled
  record early. The three action endpoints return HTTP 204 on success.

For example, creation or replacement accepts:

```json
{
  "grade_number": 1,
  "subject_code": "math",
  "question": "What is 2 + 2?",
  "content": {"type": "short-answer", "answer": "4", "original_answer": "5"},
  "explanation": "Add the two numbers.",
  "source": "Worksheet"
}
```

`explanation`, `source`, and `original_answer` are optional. `content` uses
one of these shapes:

- `single-choice` or `multiple-choice`: `options` is an array of at least two
  `{"id":"a","text":"..."}` objects and `correct_option_ids` contains
  respectively exactly one or at least one distinct option ID. The optional
  `original_answer` is free text.
- `true-false`: `answer` is a boolean, with optional `original_answer`.
- `fill-blank`: `blanks` is a nonempty ordered array of
  `{"answer":"...","original_answer":"..."}` objects; each original answer
  is optional.
- `short-answer`, `translation`, or `correction`: `answer` is required text,
  with optional `original_answer`. For correction, use the complete corrected
  text as the answer.

An invalid body or grade-subject combination returns HTTP 422; missing sessions
return 401, and unavailable or other accounts' records return 404. A recycled
record can be restored strictly before 30 days have elapsed; at the boundary it
is no longer visible or restorable, even if the application was offline.
Permanent deletion is logical only: records remain in the database, and there
is no operator recovery tool or physical erasure in this version.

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

In Practice, select a grade and subject to browse your own mistakes, then use
**Add mistake** to enter a question and its reference answer. Open a question
to see its answers, edit its content or classification, or move it to the
recycle bin. The list does not show answers. The form supports seven question
types; for fill-in questions, write the blanks in the question and enter
answers from left to right. Text in any language is preserved. Changing a
question type requires confirmation before incompatible fields are cleared.

The personal **Recycle bin** spans all grades and subjects. Records can be
restored for strictly less than 30 days, or permanently deleted earlier after
confirmation. Expired and permanently deleted records remain stored but are
not accessible through the application; there is no recovery tool or physical
erasure in this version. Protect the database and backups.

Entry is plain text only: images, OCR, formula rendering, online testing,
automatic grading, and PDF export are not available yet. Each account sees only
its own mistakes; family sharing is not implemented.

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
