# Tasks

## 1. Role-aware entry points

- [x] 1.1 Restrict `/admin` using the role returned by the existing session check and add localized access-denied feedback; verify direct visits by parent, student, administrator, and unauthenticated users with frontend tests.
- [x] 1.2 Hide the admin navigation entry for parents and students while retaining navigation between both areas for administrators; verify all three roles can use practice and administrators retain existing admin content.
- [x] 1.3 Prevent protected content from rendering with stale session state during route checks; test in-app navigation, session expiry, unexpected responses, and backend failures.
- [x] 1.4 Update the README to explain the new role boundary, unchanged shared catalog access, and existing local administrator assignment; verify the documented steps against the current CLI.

## 2. Integration verification

- [x] 2.1 Run the relevant frontend tests, lint, and build plus backend catalog and authentication tests; confirm shared catalog and health behavior remains unchanged.
- [x] 2.2 Verify both routes in a browser with parent, student, and locally assigned administrator accounts, including direct access denial and navigation; use disposable test data and record any verification limitation.
