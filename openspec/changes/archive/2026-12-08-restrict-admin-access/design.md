# Design

## Context

See the proposal for motivation. The single React application checks the
session when routes change; the session response includes the account role.
Both areas currently use the same authenticated catalog API and public health
API. There are no system-administration APIs or private question records yet.

## Goals / Non-Goals

**Goals:**

- Apply the agreed role boundary to routing and navigation without changing
  the catalog or session contracts.
- Preserve existing authentication failure handling and the existing content
  of both areas for authorized visitors.

**Non-Goals:**

- Implement system configuration, dashboards, question management, family
  relationships, cross-account access, or administrator-only APIs.
- Treat the visibility of a frontend route as server-side authorization.

## Decisions

### Use the session's current role for route decisions

Use the existing session response to select the authorized view. All signed-in
roles may enter practice; only `administrator` may enter `/admin`. Parent and
student navigation omits the admin link, and direct access renders a localized
access-denied message instead of the admin area. Keep the existing login
destination and administrator navigation between both areas.

Check the session on entry and route changes as before; do not render protected
content using a previous route's stale session state while the new check is
pending. Missing, expired, or revoked sessions continue to require login;
failed or malformed session checks remain visible errors rather than granting
access or incorrectly reporting sign-out.

Alternatives: hiding the link alone leaves direct visits unrestricted; a new
session API or persistent frontend role cache would duplicate an existing
server-supplied role and introduce avoidable synchronization issues.

### Keep shared APIs shared

Leave the catalog API available to every valid session and health behavior
unchanged. The admin page currently contains only shared catalog and health
data, so a client-side route boundary does not protect a distinct sensitive
server operation. Static frontend assets cannot be treated as secret. Any
future privileged API must independently verify a valid session and current
administrator role on the server; granting that role must not implicitly grant
access to other accounts' private data.

Alternative: restricting the existing catalog endpoint would break ordinary
practice browsing without protecting admin-specific data.

### Preserve the current admin content

Keep the existing catalog, service status, and navigation for administrators
using the established Ant Design boundary. Display the denial and any new
navigation text in English via the existing localization resources. System
management functionality will be designed separately.

## Risks / Trade-offs

- [Frontend gating is mistaken for authorization] → Explicitly leave existing
  APIs shared and require server-side checks for future privileged operations.
- [A route transition briefly shows a previously authorized view] → Gate
  protected rendering while the route's session check is pending and test
  direct and in-app navigation.
- [Existing parent and student users lose admin access] → Treat this as an
  intentional breaking change, communicate the new boundary, and keep their
  practice catalog available.

## Migration Plan

No schema or data migration is needed. Deploy the updated frontend and
documentation together; assign the administrator role using the existing
trusted local operation where necessary. Rolling back the frontend restores
the previous, less restrictive route visibility and must be treated as a
reversal of this access-boundary change.
