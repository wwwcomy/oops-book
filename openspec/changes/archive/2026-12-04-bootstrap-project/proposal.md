# Proposal

## Why

OopsBook does not yet have application code. It needs a runnable, verifiable frontend and backend foundation to reduce the risk of incrementally developing the question bank and practice features.

## What Changes

- Create a single React application with basic practice and parent management entry points, each using its agreed UI technology.
- Create a FastAPI service and health endpoint so the frontend can display service connectivity and failures.
- Establish an internationalization foundation for a future Chinese interface; the initial interface is English only.
- Configure a local SQLite foundation, development startup instructions, and basic verification without creating domain models in advance.
- Exclude registration, login, permissions, subjects and chapters, the question bank, answering, OCR, and PDF export from this change.

## Capabilities

### New Capabilities

- `application-shell`: Basic navigation, an English interface, and service status display for the practice and management entry points.
- `service-health`: Backend service health status that the frontend can check.

### Modified Capabilities

None.

## Impact

- Add frontend and backend code, dependency manifests, development configuration, basic tests, and startup documentation.
- Introduce React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Ant Design, FastAPI, and SQLite.
- Add a health-check REST endpoint; it does not indicate database readiness or full business functionality.
