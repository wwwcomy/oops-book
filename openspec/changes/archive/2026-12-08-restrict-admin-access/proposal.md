# Proposal

## Why

The current management entry point is available to every signed-in account,
but it is intended to become a system administration area rather than a place
for parents or students to manage their own questions. Restrict its access
before adding user-facing question management.

## What Changes

- **BREAKING**: Allow only authenticated administrators to enter `/admin`;
  show an access-denied message to signed-in parents and students who visit it
  directly, and hide its navigation entry from them.
- Keep the existing catalog and service status in the administrator area.
  Administrators can also use the ordinary practice interface.
- Keep the catalog API available to authenticated accounts of every role.
  The administrator role does not itself grant access to other accounts' data.
- Defer system administration functions and APIs, dashboards, family sharing,
  and question management to later changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `application-shell`: Restrict the administration entry point and its
  navigation by role while retaining the ordinary practice entry point.
- `user-authentication`: Allow the administrator role to grant access to the
  administration interface without granting cross-account data access.
- `grade-subject-catalog`: Limit catalog browsing in the administration area to
  authorized administrators while keeping catalog access in the practice area.

## Impact

- Frontend routing, role-aware navigation, access-denied feedback, localized
  text, and route tests.
- Existing session role information and catalog API remain in use; no
  administrator-only API or database migration is introduced.
- Update relevant documentation to describe the two entry points and local
  administrator assignment.
