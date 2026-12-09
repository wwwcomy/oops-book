# Design

## Context

See the proposal for motivation and the delta specs for behavior. The backend
uses SQLite schema version 2, a shared grade-subject mapping, and cookie
sessions. The practice and administration interfaces share catalog browsing;
only the former will expose mistake management. Session validation for catalog
reads currently does not return an account identity or renew the session.

## Goals / Non-Goals

**Goals:**

- Provide owner-isolated, validated personal records and reversible logical
  deletion without changing shared catalog or administrator access.
- Enforce expiry at the 30-day boundary even when the application is offline.
- Preserve existing data, session behavior, UI-library boundaries, and
  localized English interface text.

**Non-Goals:**

- Define automatic grading, online practice, family sharing, or cross-account
  access.
- Physically erase records or implement operator recovery tooling.
- Detect blank positions in the question text or infer correctness from the
  original answer.

## Decisions

### Store owned records with typed question content

Add a versioned SQLite migration for mistake records with a stable identifier,
owner, grade-subject association, question type, plain-text question, optional
source and explanation, deletion status, and deletion timestamp. Validate
grade and subject together against the existing association, not just
separately. Do not impose uniqueness on question text.

Represent type-specific content in a structured, validated JSON value, with
discriminated request/response models: ordered options and correct option
identifiers for choice questions, a true/false reference answer, ordered
per-blank answer pairs for fill-in, and text reference answers for short
answer, translation, and correction. Retain optional original answers as text,
except for fill-in where each blank has its own optional original answer.
Validate nonempty required fields, correct-option membership and counts, and
the minimum two options on the server. Store updates atomically and preserve
user-supplied language and punctuation.

Alternatives: separate tables for every type add joins and migrations before
there is shared question-bank or grading behavior; unstructured answer text
cannot reliably preserve ordered blanks or choice selections.

### Authorize on the server and keep reads safe

Resolve the current account from the validated session server-side, extending
the existing non-renewing session-validation path rather than trusting a
client-supplied owner or role. Scope every query and mutation, including
recycle and restore, to that account and the allowed effective status; use the
same not-found response for inaccessible and nonexistent records. Administrator
is not an ownership bypass.

Keep reads non-renewing like the catalog and use the existing protected
session-renewal flow for user activity. Protect every state-changing request
with the existing same-origin and JSON checks. Use repository-level
owner/status predicates and transaction boundaries so simultaneous restore,
edit, and delete cannot act on an invalid state. Return list summaries without
answers; return full details only for an authorized active record.

Alternative: frontend-only checks or caller-provided account IDs could expose
other users' data, and renewing on GET would introduce an unprotected state
change.

### Derive effective permanent status at the deadline

Use active, recycled, and permanently deleted logical states. Record the server
time when recycling and clear it when restoring; a later deletion gets a new
timestamp. Treat recycled records as permanently deleted as soon as the
elapsed time reaches 30 days, regardless of whether a scheduler ran or the
service was offline. Apply this effective-state predicate to every read and
mutation; an explicit early permanent deletion changes the stored state.
Expired states can be materialized during a later authorized mutation, but
reads need not write. No operation physically removes the record.

Alternatives: a background job alone could leave expired data accessible
while the process is stopped; permanently deleting database rows would
contradict the retention decision. Exact-boundary and concurrent-operation
tests must use controlled server time.

### Keep the user flow within practice

Extend the existing practice catalog selection to show an owned list and
create/detail/edit flows; keep the administration placeholder unchanged.
Provide one practice-area recycle-bin entry spanning grades and subjects.
Show question and type, not answers, in lists; show answers on detail.
Use the existing practice UI components and English localization resources.

Choice options are editable; filling a blank uses ordered answer entries while
the question text remains free-form. Warn before changing type, clear only
incompatible type-specific form fields after confirmation, and do not persist
until the entire edit passes validation. A permanent-delete confirmation is
required; cancel and failed saves preserve the appropriate state or unsaved
input. Surface loading, empty, expired-session, and failure states distinctly.

Alternative: putting management in `/admin` would exclude ordinary accounts
and blur the agreed system-administration boundary.

## Risks / Trade-offs

- [Logical deletion retains sensitive data indefinitely] → Document database
  and backup protection and the absence of a user-facing recovery or physical
  erasure guarantee.
- [Free-form blank markers can disagree with entered answers] → Clearly
  label left-to-right answer order; defer position-aware practice to a later
  design.
- [Large scope across seven formats and deletion states] → Implement and test
  typed validation, ownership, retention, and UI flows incrementally.
- [Concurrent state changes or an interrupted migration] → Use guarded
  transactions and test conflicts, rollback, and preserved existing data.

## Migration Plan

Before upgrading, create a private consistent SQLite backup. Add the new
schema through the existing atomic lazy initialization path, preserving
version-2 catalog, accounts, and sessions and keeping startup and health
database-independent. To roll back to code that only supports version 2, stop
writers and restore the pre-upgrade backup; doing so loses records and account
or session changes made since the backup.
