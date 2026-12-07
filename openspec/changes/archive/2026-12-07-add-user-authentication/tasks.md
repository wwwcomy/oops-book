# Tasks

## 1. Account storage and security foundations

- [x] 1.1 Add maintained Argon2id and email-validation dependencies; verify the backend environment installs with the existing setup command.
- [x] 1.2 Implement versioned, transactional, concurrent-safe lazy SQLite initialization for users and sessions; test repeated initialization, database failures, configured paths, and that startup and `/api/health` still do not create or inspect the database.
- [x] 1.3 Implement shared email normalization, syntax validation without DNS, password policy and hashing, and constrained roles; test case-insensitive duplicates, invalid inputs, hash verification, and the absence of plaintext passwords.

## 2. Authentication API and sessions

- [x] 2.1 Implement registration and login with parent/student selection, generic invalid-login errors, automatic registration login, and atomic account/session creation; test valid and invalid registration, duplicate emails, administrator rejection, credentials, and session creation.
- [x] 2.2 Implement server-resolved identity and persisted opaque sessions with 30-day inactivity renewal and a 180-day absolute limit; test cookie attributes and expiry, token digests, restart persistence, both expiry boundaries, renewal near the absolute limit, concurrent revocation, logout, and isolation of current-account responses.
- [x] 2.3 Enforce configured same-origin JSON requests for state-changing auth operations and secure cookies for HTTPS; test missing and untrusted origins, non-JSON requests, trusted requests, and that rejected requests do not change state.
- [x] 2.4 Document the authentication API, email and password rules, origin and cookie configuration, and unverified-email limitations; verify the documented loopback login flow and public health endpoint.

## 3. Trusted local account operations

- [x] 3.1 Implement a local-only operator command for assigning administrator to an existing account; test successful assignment, unknown accounts, role constraints, and the absence of a public promotion API.
- [x] 3.2 Implement interactive password reset with a non-echoing prompt and atomic session revocation; test valid and invalid passwords, unknown accounts, failed transactions, old and new credentials, and revocation of all prior sessions.
- [x] 3.3 Document how a server operator runs these commands against the configured database, including access restrictions and non-disclosure of passwords; verify the documented commands with a disposable database.

## 4. Authentication interface and guarded entry points

- [x] 4.1 Add English-localized registration and login forms, parent/student role selection, automatic sign-in after registration, and visible validation or backend errors; test successful and rejected submissions and unavailable backend behavior.
- [x] 4.2 Add session restoration, logout, and guards for `/practice` and `/admin`; test authenticated navigation, unauthenticated direct access, session renewal and expiry, logout, and backend-unavailable or unexpected-response handling.
- [x] 4.3 Preserve the practice and management UI-library boundaries and signed-in health feedback; update existing shell tests and verify both areas render with the appropriate controls.

## 5. Deployment and integration

- [x] 5.1 Document local-network same-origin HTTPS deployment, trusted certificates, public origin, secure cookies, host binding, open-registration risks, and database backup/rollback; verify the documented configuration supports the stated login flow.
- [x] 5.2 Run `make check` and verify registration, reload, logout, and direct access to both frontend routes in a browser against the backend; report any environment limitations or failures.

## Workflow follow-up

- After review and archive, update the application-shell specification's
  purpose if necessary so it describes practice and management as entry
  points rather than role-exclusive areas.
