# Proposal

## Why

Users can browse the shared grade and subject catalog but cannot yet record
or revisit mistakes from paper homework and exams. Personal mistake management
provides the first useful step toward later practice and printable worksheets.

## What Changes

- Let signed-in users manually create, view, edit, and logically delete their
  own text-only mistake records in the practice area.
- Support single choice, multiple choice, true/false, fill-in-the-blank, short
  answer, translation, and correction questions, including required reference
  answers and optional original wrong answers, explanations, and sources.
- Organize each record under one valid catalog grade and subject; allow duplicate
  questions and moving records between valid classifications.
- Add a personal unified recycle bin with restore, confirmed permanent logical
  deletion, and automatic expiration after 30 days. Permanently deleted records
  remain stored but are not exposed through the application.
- Preserve the administrator area's current catalog placeholder and the
  shared authenticated catalog API.
- Defer family sharing, online practice and grading, chapters, images, OCR,
  formula rendering, PDF export, keyword search, type filtering, and local
  operator recovery tooling.

## Capabilities

### New Capabilities

- `mistake-management`: Personal mistake records, question formats, and
  logical deletion and recovery.

### Modified Capabilities

- `grade-subject-catalog`: Selecting a subject in practice opens the user's
  mistake list rather than the question-unavailable placeholder.

## Impact

- FastAPI request schemas, authenticated owner-scoped operations, services,
  repositories, and a versioned SQLite migration.
- Practice-area navigation, forms, lists, details, recycle bin, and English
  localization; the existing administrator UI remains separate.
- Backend and frontend tests and documentation covering data isolation,
  retention, migration, and recovery limitations.
