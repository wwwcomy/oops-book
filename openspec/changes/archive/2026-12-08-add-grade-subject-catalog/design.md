# Design

## Context

The current application has two authenticated entry points; login and
navigation renew the session through the protected `POST /api/auth/session`
endpoint. SQLite schema version 1 initializes lazily in an immediate
transaction. The health endpoint intentionally does not open the database.
See the proposal and delta specs for scope and observable behavior.

## Goals / Non-Goals

**Goals:**

- Maintain one catalog with stable identifiers and an explicit, testable
  grade-to-subject mapping.
- Reuse existing authentication and localization conventions while keeping
  catalog access and initialization within the existing backend layers.
- Upgrade existing databases without losing accounts or sessions.

**Non-Goals:**

- Define or implement questions, question ownership, grade assignment, or
  question-to-subject relations. The discussed future many-subject relationship
  is not implemented or specified by this change.
- Provide catalog editing, per-user customization, curriculum variants, or
  new role privileges.

## Decisions

### Persist one shared catalog

Add tables for grades, subjects, and grade-subject associations. Grade numbers
1–12 and stable subject codes identify records; the association has a unique
grade/subject pair and foreign keys. A versioned migration seeds the agreed
data once in the same transaction as the schema change. It is not tied to
account registration and does not recreate or overwrite data on each read.
English display strings live in frontend localization resources keyed by the
stable codes, allowing future translations without changing identifiers.

Alternatives: per-user copies add unnecessary duplication; frontend-only or
backend configuration would require a later migration before questions could
refer to persisted subjects. The catalog is shared, but this design does not
give any account access to another account's data.

### Upgrade within existing lazy initialization

Extend the existing versioned SQLite initializer from version 1 to version 2.
New databases run the existing version-1 creation followed by the version-2
migration; existing version-1 databases run only the latter. Table creation,
seed data, and version update commit atomically under `BEGIN IMMEDIATE`.
Keep existing account and session tables and values intact, reject unsupported
versions, and preserve the no-database-on-startup-or-health behavior.

Alternative: startup seeding would change health and startup semantics and
could fail before the application can report its existing health status.

### Read-only API and explicit session renewal

Expose an authenticated `GET /api/catalog` returning one JSON object with a
`grades` array ordered by grade number. Each item has `number` and a `subjects`
array of stable subject codes. The backend derives the mapping from SQLite;
both frontends consume this one response. Validate session cookies on the
server, checking revocation and both expiry limits. GET validation is read-only
and does not update session timestamps or cookies; a 401 represents an invalid
session. Do not rely on the frontend route guard as authorization.

The existing same-origin JSON `POST /api/auth/session` remains responsible for
renewal and cookie updates. Entry navigation already calls it; catalog grade
and subject selections must also call it before applying the selection, so
user activity renews the session without introducing a state-changing GET.
On an explicit unauthenticated response, require login; on network or malformed
responses, show an error instead of asserting logout or success. Preserve
expiry boundaries and atomic renewal/revocation behavior.

Alternative: renewing in GET would create a state-changing request without the
existing same-origin/JSON protection; making the catalog public would bypass
the agreed authenticated browsing boundary.

### Share data and behavior, preserve interface boundaries

Use a shared typed catalog client and selection logic for both routes. Render
the practice controls using the existing Tailwind/shadcn approach and the
management controls using Ant Design. Each entry starts with no grade selected;
changing a grade clears the selected subject. Subject selection shows only the
chosen labels and an explicit unavailable message. Handle loading, failed
requests, retries, session expiry, and stale responses without presenting a
failure as an empty catalog. Keep existing navigation, logout, and health
feedback.

## Risks / Trade-offs

- [Curricula differ by region and school] → Treat the selected mapping as a
  simplified default, not an authoritative nationwide curriculum.
- [Schema migration or concurrent initialization fails] → Apply the migration
  atomically, test concurrent initialization and injected failures, and leave
  the old schema version intact on rollback.
- [Session expires between page load and interaction] → Revalidate on each
  selection, handle explicit 401 separately from transport/server failures,
  and never renew through GET.
- [Catalog or localization data diverges] → Keep stable subject codes and test
  every expected grade mapping and every displayed built-in label.

## Migration Plan

Back up the SQLite database before deploying. On the first database operation,
the version-2 migration seeds the catalog transactionally; existing accounts and
sessions remain usable. For rollback, stop the application and restore a
pre-upgrade backup before running code that only supports version 1; restoring
that backup also discards any account or session changes made since the backup.
The deployment operator must account for those changes before restoring.
