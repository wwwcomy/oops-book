# Proposal

## Why

Signed-in users currently see placeholder pages rather than the grades and
subjects needed to navigate their future mistake books. A shared, built-in
catalog provides a small first business capability without prematurely defining
question management or grading.

## What Changes

- Provide a system-wide SQLite catalog of grades 1–12, eight built-in subjects,
  and the agreed grade-to-subject mappings, initialized without per-user copies.
- Let signed-in users browse grades and the subjects for a selected grade in
  both practice and management. Start without a selected grade, and explain
  that question functionality is not yet available when a subject is selected.
- Preserve existing accounts, sessions, authentication, and public health
  behavior when initializing or upgrading the database.
- Keep this change read-only: custom grades and subjects, questions, practice,
  OCR, and PDF export are out of scope.

## Capabilities

### New Capabilities

- `grade-subject-catalog`: Shared built-in grade and subject data and
  authenticated browsing in both application areas.

### Modified Capabilities

- `application-shell`: Replace the signed-in entry-point placeholder scenario
  with catalog browsing while preserving navigation and authentication.

## Impact

- Backend SQLite schema initialization, repository and service layers, and
  authenticated catalog API.
- Frontend practice and management pages, shared catalog handling, and English
  localization.
- Backend and frontend tests and relevant startup/API documentation.
