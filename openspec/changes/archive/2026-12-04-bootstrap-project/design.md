# Design

## Context

The repository contains only OpenSpec configuration; it has no application code, existing API, or database. See the proposal for motivation and scope, and the two delta specs for observable behavior.

## Goals / Non-Goals

**Goals:**

- Establish a development foundation with one repository, one frontend build, and a separate backend service.
- Verify that both UI technologies coexist in one application and that the frontend can communicate with the backend.
- Provide a usable foundation for internationalization and SQLite without prematurely defining domain models.

**Non-Goals:**

- Do not establish a production deployment strategy, login sessions, role permissions, domain tables, or database migrations.
- Do not provide Chinese translations or language switching; provide a clear path for adding language resources later.

## Decisions

### Single Application and Routing

Use separate `frontend/` and `backend/` directories. The frontend is one React + TypeScript + Vite application, with client-side routes for `/practice` and `/admin` and the root path navigating to the practice entry point. Both entry points are placeholders without business data, link to each other, and must support direct access and refresh.

Compared with two separate applications, this requires maintaining only one build and deployment, but the UI dependencies must coexist. Route-based lazy loading can be added later. A future production deployment must configure an SPA fallback for frontend routes; this change requires only verifiable local development and builds.

### Coexisting UI Libraries

The practice entry point uses Tailwind CSS and project-owned shadcn/ui components; the management entry point uses Ant Design. Include a simple component in each entry point to verify integration. Do not combine both libraries' global resets indiscriminately: disable Tailwind's global Preflight and explicitly provide necessary styles for practice components; check that management forms, buttons, and layout are not unintentionally overridden. Compared with separate applications, style isolation requires more maintenance but retains the simplicity of a single application.

### Health Check and Development Proxy

FastAPI exposes `GET /api/health`, returning HTTP 200 and `{"status": "ok"}` on success. The health check indicates only that the process is responding and does not access the database. The Vite development server proxies `/api` to the local FastAPI service, so browser requests use relative paths without enabling cross-origin access for local development. Future cross-origin deployment requires a separate CORS and authentication design.

The frontend requests this endpoint on each entry page and displays loading, success, or failure. Network errors, unsuccessful HTTP statuses, and responses that do not match the contract must not be shown as success. Compared with browser requests to hard-coded ports, the proxy reduces cross-origin configuration in development.

### Internationalization

Use `react-i18next` and English resource files for application text, and configure the English Ant Design locale. Do not add Chinese content or a language selector yet; the language of question content is outside this change. Compared with hard-coded strings, this provides a single entry point for future translations but requires maintaining resource keys.

### SQLite Foundation

The backend uses the standard-library `sqlite3` module to provide a configurable local database path and an explicit connection entry point. The default file resides in a local data directory excluded from version control; connection errors must be exposed to the caller. Startup and health checks neither create a database nor imply its availability; tests verify connections using temporary paths. Defer the choice of ORM, migrations, and domain tables until the domain model is clear, avoiding meaningless empty migrations now.

### Verification and Documentation

Provide automated backend tests for the health endpoint and SQLite connection, and frontend tests for status display on success, network failure, non-2xx responses, and invalid responses. Run the TypeScript build and verify that both routes and UI libraries coexist. Document dependencies, installation, startup, tests, the proxy, and the database path; do not rely on undocumented environment variables.

## Risks / Trade-offs

- [The two component libraries' styles may conflict] → Disable global Preflight, inspect real components in both entry points, and continue checking as the application grows.
- [A single application may load unnecessary UI code] → Focus on correctness initially; split by route if needed, without making performance optimization an acceptance criterion.
- [There is currently no access control] → Display placeholders only, without storing or displaying user data; implement backend authorization before adding real management functionality.
- [Process health does not imply business availability] → The endpoint and interface report service responsiveness only and do not claim database readiness.

## Migration Plan

This is an empty repository with no historical data to migrate. Start the backend and frontend separately as documented for development. To undo this foundation, revert the code and configuration introduced by this change. The change creates no business data; users decide whether to retain any local SQLite files created in practice.
