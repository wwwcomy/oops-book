# Tasks

## 1. Shared catalog storage

- [x] 1.1 Add SQLite version-2 grade, subject, and association tables with stable identifiers and the agreed seed mapping; verify all 12 grades and exact subject sets with database tests.
- [x] 1.2 Implement atomic lazy migration from version 1 and fresh initialization through version 2; verify existing accounts and sessions survive, repeated and concurrent initialization are safe, and injected migration failure rolls back.
- [x] 1.3 Preserve unknown-version rejection and startup/health database independence; update existing database tests and verify them against version 2.

## 2. Authenticated catalog API

- [x] 2.1 Add repository and service reads plus a typed `GET /api/catalog` response; verify the exact ordered response, shared results across accounts, and absence of catalog mutation endpoints.
- [x] 2.2 Add read-only server-side session validation for catalog access; verify valid roles, missing, expired, and revoked sessions, and confirm GET does not renew session timestamps or cookies.
- [x] 2.3 Document the endpoint, lazy migration, backup and rollback precautions in the README; verify examples and behavior match the implemented API.

## 3. Catalog browsing

- [x] 3.1 Add a shared typed catalog client and English localization for grade and subject identifiers; verify valid and malformed responses and all built-in labels with frontend tests.
- [x] 3.2 Implement grade and subject browsing in both areas using their existing UI libraries; verify no initial selection, exact grade filtering, subject placeholder, and clearing selection when changing grades.
- [x] 3.3 Revalidate and renew sessions through the existing protected POST before applying grade or subject selections; verify expiry, revocation, network and malformed-response handling, and that failures are not reported as signed out or successful.
- [x] 3.4 Handle catalog loading, retries, failed or stale responses, and explicit unauthenticated responses; verify both areas expose errors rather than an empty or authenticated catalog.
- [x] 3.5 Preserve navigation, logout, health feedback, and both protected routes; update affected frontend tests and verify existing workflows.

## 4. Integration verification

- [x] 4.1 Run `make check` and resolve regressions caused by the change; verify backend tests, frontend tests, lint, and build pass.
- [x] 4.2 With a disposable database, verify both routes in a browser: initial state, grade mappings, subject placeholder, navigation, and session expiry/error handling; record any environment limitation.

  Browser request interception continued returning the injected 503 after
  removing the route, so successful retry was verified by frontend tests rather
  than in that browser session.
