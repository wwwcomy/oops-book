# Proposal

## Why

OopsBook currently has no accounts or authentication, so family members cannot
use separate identities or keep their future learning records private. The
first account capability should support a small family deployment on a local
network without requiring an email service.

## What Changes

- Add self-service email and password registration and login, logout, and
  sessions that expire after 30 days of inactivity or 180 days in total.
  Registration signs the new user in immediately.
- Let registrants choose the parent or student role. Reserve the administrator
  role for assignment by a trusted local operator; roles do not grant
  additional management or cross-account permissions in this change.
- Provide trusted local operator procedures to reset a user's password and
  assign the administrator role. Do not send verification or reset emails.
- **BREAKING**: Require a logged-in user to access both the practice and
  management entry points; unauthenticated visitors are directed to login.
- Establish server-side identity and account isolation for future private data,
  without implementing question management or family relationships.
- Document secure local-network access and operation, including the limits of
  unverified email addresses and open registration.

## Capabilities

### New Capabilities

- `user-authentication`: Registration, login, sessions, roles, and trusted local
  account operations.

### Modified Capabilities

- `application-shell`: Require authentication before displaying either
  application entry point, while retaining both interfaces and service status.

## Impact

- FastAPI gains account and session storage, authentication APIs, password
  hashing, and local operator commands using the configured SQLite database.
- The React application gains localized authentication screens, session
  handling, and protected routes. Both existing UI-library boundaries remain.
- Backend and frontend tests and setup documentation change. New backend
  dependencies may be needed. The public health endpoint retains its existing
  service-responsiveness contract.
