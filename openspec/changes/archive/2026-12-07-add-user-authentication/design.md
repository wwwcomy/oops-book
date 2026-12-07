# Design

## Context

The backend exposes a public health endpoint and a configurable SQLite
connection, but has no account tables or authentication. Startup and health
checks do not create a database. The frontend is a single Vite application:
`/practice` uses the shadcn/Tailwind area and `/admin` uses Ant Design.
Development proxies `/api` to FastAPI. See the proposal and delta specs for
the requested behavior.

## Goals / Non-Goals

**Goals:**

- Support revocable, persistent sessions with inactivity and absolute limits,
  and local account operations without introducing an email service.
- Keep authentication and role assignment authoritative on the backend, while
  preserving both frontend UI-library boundaries and the public health contract.

**Non-Goals:**

- Implement question data, family relationships, role-based management
  permissions, account sharing, email verification, or email-based recovery.
- Provide automated TLS provisioning or deploy a production hosting stack.

## Decisions

### Accounts and initialization

Add a `users` table with an internal ID, normalized unique email, Argon2id
password hash, role (`parent`, `student`, or `administrator`), and creation
time. Normalize email consistently at registration, login, and local
operations; treat addresses case-insensitively for uniqueness and lookup. Check
syntax without DNS or mailbox verification. As a proposed initial policy,
accept passwords of 8 to 128 characters and apply it identically to
registration and password reset. Do not log passwords or session credentials.

Add a small versioned, transactional SQLite schema initialization path, invoked
when an authentication request or local account operation needs the database.
It must be idempotent and safe under concurrent requests. Do not open the
database during startup or health checks. SQLite constraints enforce unique
emails and valid roles; report database failures instead of treating them as
successful authentication.

Alternatives: storing plaintext passwords is unsafe. A full ORM and migration
framework are unnecessary for this first small schema; the versioned schema
provides an explicit upgrade point for later changes.

### Authentication and browser sessions

Use a maintained Argon2id password-hashing library and an email syntax
validation library. Login failure uses the same public message for unknown
emails and wrong passwords, including a dummy password-hash verification for
unknown accounts. Registration and login each create a fresh, cryptographically
random opaque session token. Persist its cryptographic digest, user ID,
creation time, and last activity time in a `sessions` table; never expose
tokens in JSON or URLs. A session expires at the earlier of 30 days after
its last activity or 180 days after its creation. Successful authenticated
user activity renews the inactivity deadline, but never the absolute
deadline. Set or refresh the cookie expiry to the same effective deadline.
Opening or reloading the application and explicit authenticated user actions
count as activity; public health checks and automatic background polling do
not. A persisted session survives browser and backend restarts.

Validate and renew the session atomically against both expiry limits and
revocation so concurrent requests cannot revive a logged-out or reset
session. Logout deletes the current server-side session and clears the cookie.

Use an `HttpOnly`, `SameSite=Strict`, path-scoped cookie; enable its `Secure`
attribute for HTTPS deployment. Resolve the current account on the server for
each protected request. Protect state-changing browser requests, including
registration, login, and logout, by requiring JSON and an exact match against a
configured public origin using the `Origin` header; reject missing or
untrusted origins. The origin is explicitly configured, not derived from
untrusted forwarding headers. Keep the frontend and API on the same origin
through the existing Vite proxy in development or a reverse proxy for LAN
deployment. Reject unexpected session responses in the frontend.

Alternatives: JWTs complicate immediate revocation after logout or reset.
Browser storage exposes bearer tokens to scripts; cookie-backed opaque sessions
avoid that exposure but require explicit CSRF protection.

### Role and operator boundaries

Public registration accepts only parent and student. A trusted local CLI
operating on the configured database assigns the administrator role; no HTTP
endpoint or frontend control can assign it. The CLI also resets passwords
through an interactive, non-echoing prompt rather than command-line arguments.
Reset validates the same password policy and updates the password hash and
revokes all of the account's sessions in one transaction. Unknown accounts
and failures exit nonzero without partial changes. The operator boundary is
access to the server and database, not the administrator application role.

All three roles can use both application areas but receive no extra application
permissions in this change. Server-side authenticated identity is available
for future ownership checks; no future data model or cross-account policy is
invented here. An HTTP-accessible administration API was rejected because it
would require an authorization and recovery model outside this scope.

### Frontend and local network

Add English-localized registration and login forms, an explicit logout
control, and an authentication state check on initial load. A guard for both
entry points distinguishes a confirmed unauthenticated response from network or
unexpected-response errors; only the former redirects to login. Successful
registration creates a session and enters the application. Retain the
existing area-specific components and backend health feedback for signed-in
users; leave the health endpoint unauthenticated.

Keep the existing loopback development workflow. Document a same-origin HTTPS
reverse-proxy deployment for LAN use, including trusted local certificates,
the public origin and secure-cookie settings, host binding, and the fact that
exposing the service to other networks also exposes registration. Do not
silently disable secure cookies for LAN HTTP. Do not claim that a private
network alone protects passwords in transit.

## Risks / Trade-offs

- [Unverified email can be mistyped or claimed by another registrant] -> Explain
  the limitation; a local operator can inspect account records, but recovery
  is not guaranteed if the intended account cannot be identified. Do not
  claim email ownership.
- [Open registration is available to anyone who can reach the service] ->
  Document network exposure and avoid public Internet deployment without
  revisiting registration, abuse protections, and operations.
- [Local operator access is powerful] -> Restrict server/database access,
  require local commands, and avoid exposing account operation endpoints.
- [Session or CSRF configuration error causes insecure or unusable login] ->
  Require exact-origin checks, test rejection paths, and document HTTPS,
  trusted certificates, origin configuration, and secure cookies together.
- [SQLite or schema initialization fails] -> Surface the error; never create a
  success-shaped session. Preserve the independent health response.

## Migration Plan

1. Back up any existing configured database before applying schema changes.
2. Deploy backend and frontend together; initialize the schema lazily on the
   first account operation. Existing anonymous entry-point access will change.
3. Configure the local public origin and HTTPS reverse proxy for LAN access;
   verify registration, login, logout, and local recovery.
4. To roll back, stop the services and restore the previous application and,
   if necessary, the pre-change database backup. This discards accounts and
   sessions created since that backup; preserve a separate copy before
   restoring. Do not delete the live database as a rollback shortcut.
