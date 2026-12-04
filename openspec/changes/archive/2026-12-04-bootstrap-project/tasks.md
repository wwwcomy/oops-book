# Tasks

## 1. Backend Foundation

- [x] 1.1 Initialize the FastAPI project and dependencies and provide `GET /api/health`; run endpoint tests verifying HTTP 200, JSON `{"status": "ok"}`, and no authentication requirement.
- [x] 1.2 Add a configurable SQLite path and explicit connection entry point, excluding local database files from version control; test successful connection and error propagation using temporary paths, and verify startup and health checks do not create a database.
- [x] 1.3 Document backend installation, startup, testing, and the database path; start the service and run tests using the documented instructions.

## 2. Frontend Foundation and Interfaces

- [x] 2.1 Initialize the React + TypeScript + Vite application and routes; verify that `/practice` and `/admin` support direct access, refresh, and navigation between them, and that the root path opens the practice page.
- [x] 2.2 Configure Tailwind CSS, shadcn/ui, and Ant Design with Tailwind global Preflight disabled; display components in both entry points and check that practice styles do not affect management buttons, forms, or layout.
- [x] 2.3 Configure English resources and the English Ant Design locale, using internationalization resources for entry-page and status text; verify visible text on both entry points is English.
- [x] 2.4 Document frontend installation, startup, build, and testing; run the documented commands and verify the TypeScript build succeeds.

## 3. Frontend and Backend Integration

- [x] 3.1 Configure the Vite `/api` development proxy and connect the health endpoint; automatically test loading, success, network failure, non-2xx, and invalid responses, ensuring failures are not displayed as success.
- [x] 3.2 Document frontend-backend connectivity and proxy configuration in the startup instructions; start both services as documented and verify the UI displays availability while the backend runs and an unconfirmed status after it stops.

## 4. Integration Acceptance

- [x] 4.1 Run frontend and backend tests and the frontend production build; check direct access, refresh, navigation, English text, and UI styles for both entry points in a browser.
- [x] 4.2 Confirm this change introduces no accounts, domain tables, or other business functionality, and that health status is not described as database readiness.
