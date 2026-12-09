# Tasks

## 1. Persistence and account identity

- [x] 1.1 Add an atomic versioned SQLite migration for owned mistakes, valid grade-subject associations, content, and deletion state; test fresh initialization, upgrades preserving accounts/catalog/sessions, repeat initialization, and rollback on failure.
- [x] 1.2 Extend non-renewing session validation to return the authenticated account identity without trusting client input; test invalid, expired, and revoked sessions and unchanged read-only renewal behavior.
- [x] 1.3 Document the new migration, private backup and rollback procedure, and indefinite retention of logically deleted records; check the instructions against the migration.

## 2. Mistake operations

- [x] 2.1 Define typed request and response models for all seven question types and validate required text, option counts and selections, ordered blanks, and optional original answers; test valid and invalid examples for each type.
- [x] 2.2 Implement owner-scoped repository and service operations to create, list, view, edit, and reclassify active mistakes; test catalog combinations, duplicate text, preserved user content, atomic invalid edits, and moves between classifications.
- [x] 2.3 Implement guarded recycle, restore, early permanent deletion, and effective 30-day expiry without physical deletion; test exact boundaries, repeated deletion after restore, offline expiry, retained database content, and conflicting state transitions.
- [x] 2.4 Expose authenticated API operations with server-side ownership and existing same-origin/JSON protection for mutations; test missing sessions, another user's IDs, administrator isolation, inaccessible permanent records, and rejected forged requests.
- [x] 2.5 Document the mistake API, session behavior, retention boundary, and lack of operator recovery or physical erasure; verify documented requests and responses with API tests.

## 3. Practice interface

- [x] 3.1 Replace the practice subject placeholder with the selected classification's active list, empty state, detail view, and navigation; test owner-facing list content, hidden list answers, detail information, failures, retries, and preserved administration placeholder.
- [x] 3.2 Implement localized create and edit forms for all seven types with flexible choice options, ordered fill-in answers, required reference answers, optional information, and saved classification changes; test valid input, validation, Chinese text, and failed-save input preservation.
- [x] 3.3 Add the type-change warning and confirmation, clear incompatible form fields only after confirmation, and preserve saved data when an edit is cancelled; test confirmation, cancellation, and successful save.
- [x] 3.4 Add the unified personal recycle bin, restore, and confirmed early permanent deletion; test grade/subject labels, expiration handling, cancellation, and visible failures.
- [x] 3.5 Update frontend user documentation for the practice-area workflow, text-only limitation, recycle-bin rules, and deferred functionality; verify it matches the implemented interface.

## 4. Integration verification

- [x] 4.1 Run relevant backend and frontend tests, lint, and the frontend build; confirm catalog, authentication, health, and administrator entry behavior are preserved.
- [x] 4.2 With disposable data, verify two accounts, question entry and editing, classification, recycle/restore, permanent deletion, and both application areas in a browser; record any verification limitation.
