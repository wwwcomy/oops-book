# OopsBook Agent Guide

## Project context

OopsBook is a web app intended to help families collect and revisit children's
mistakes through online practice and printable worksheets. The planned features
include separate parent and child accounts, subject and chapter selection,
question management, OCR-assisted entry, and PDF export. Question types are
single choice, multiple choice, true/false, fill-in-the-blank, and short answer.

These are goals, not a description of completed functionality. Account creation,
family relationships, question assignment, grading, and the definition of a
wrong answer still require product decisions. Do not invent these rules or
assume a planned feature is implemented.

## Repository

- `frontend/`: one React, TypeScript, and Vite application. `/practice` uses
  Tailwind CSS and shadcn/ui; `/admin` uses Ant Design for management.
- `backend/`: Python FastAPI REST API and a configurable SQLite connection.
  `/api/health` reports service responsiveness, not database readiness.
- `openspec/specs/`: current behavior specifications. `openspec/changes/`:
  active and archived changes.
- `README.md`: installation, startup, environment requirements, and commands.

## Working conventions

- Write project documentation in English unless Chinese is explicitly requested.
  This does not restrict the language of user-provided question content.
- Keep the initial interface in English and put UI text in the existing
  internationalization resources; preserve the ability to add Chinese later.
- Keep the two frontend areas in one application. Preserve their UI library
  boundaries and avoid global Tailwind Preflight or other resets that break
  Ant Design.
- Keep backend business rules and future authorization checks on the server;
  hiding frontend controls alone is not access control.
- Treat children's data and uploaded images as sensitive. Do not commit real
  user data, local databases, secrets, or credentials; do not send them to
  external services without authorization.
- For nontrivial behavior changes, check the relevant OpenSpec specifications
  and active changes first. Use an OpenSpec change to agree on scope and
  acceptance criteria before implementation. Small documentation-only edits
  need not create a change.
- Make focused changes, preserve existing behavior, and update directly affected
  documentation and tests. Surface errors rather than silently treating them as
  success.

## Validation

Run the relevant checks from the repository root; add focused tests for new or
changed behavior. `make check` runs tests, lint, and the frontend build;
`make coverage` generates both coverage reports. Individual checks are:

```sh
(cd backend && .venv/bin/python -m pytest -q)
(cd backend && .venv/bin/python -m ruff check app tests)
(cd frontend && npm test)
(cd frontend && npm run lint)
(cd frontend && npm run build)
```

For frontend changes, check both relevant routes in a browser when appropriate.
See `README.md` for dependency installation and how to start the services.
