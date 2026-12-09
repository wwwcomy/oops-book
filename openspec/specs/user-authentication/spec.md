# user-authentication Specification

## Purpose

Provide separate local-family accounts with secure authentication and trusted
local account recovery.

## Requirements

### Requirement: Email and password registration
The system SHALL allow a visitor with access to the application to register
with a valid email address, a password, and either the parent or student role.
Successful registration SHALL create a distinct account and sign it in.

#### Scenario: Register a student
- **WHEN** a visitor submits a valid unused email, acceptable password, and the student role
- **THEN** the system creates the account with that role and establishes a login session

#### Scenario: Register a parent
- **WHEN** a visitor submits a valid unused email, acceptable password, and the parent role
- **THEN** the system creates the account with that role and establishes a login session

#### Scenario: Duplicate email
- **WHEN** a visitor submits an email already associated with an account
- **THEN** registration is rejected without modifying the existing account

#### Scenario: Invalid registration
- **WHEN** a visitor submits an invalid email, an unacceptable password, or an unsupported role
- **THEN** registration is rejected without creating an account or session

#### Scenario: No email verification
- **WHEN** a visitor registers using a valid email address
- **THEN** registration does not require mailbox verification or send email

### Requirement: Password authentication
The system SHALL authenticate an existing account using its email and password
and SHALL reject invalid credentials without establishing a session.

#### Scenario: Correct credentials
- **WHEN** a user submits the account's email and correct password
- **THEN** the system establishes a session for that account

#### Scenario: Incorrect credentials
- **WHEN** a user submits an unknown email or incorrect password
- **THEN** the system rejects the login with a generic credential error

### Requirement: Session lifetime and renewal
The system SHALL expire a session after 30 days of inactivity or 180 days
from its creation, whichever occurs first. Valid user activity SHALL renew the
inactivity period without extending the 180-day limit. Expired and revoked
sessions SHALL NOT be renewed.

#### Scenario: Return before inactivity expiry
- **WHEN** a user returns with an unrevoked session less than 30 days after its last activity and less than 180 days after its creation
- **THEN** the system recognizes the signed-in account and renews the inactivity period, subject to the 180-day limit

#### Scenario: Inactivity expiry
- **WHEN** a request presents a session 30 or more days after its last activity
- **THEN** the system treats the request as unauthenticated and does not renew the session

#### Scenario: Absolute expiry despite activity
- **WHEN** a request presents a session 180 or more days after its creation, even if it has recent activity
- **THEN** the system treats the request as unauthenticated and does not renew the session

#### Scenario: Renewal near the absolute limit
- **WHEN** a user is active less than 30 days before the session reaches its 180-day limit
- **THEN** the renewed session expires no later than that 180-day limit

#### Scenario: User logs out
- **WHEN** a signed-in user logs out
- **THEN** the current session is revoked and cannot be used to authenticate subsequent requests

### Requirement: Account roles
The system SHALL record one of parent, student, or administrator for each
account. Public registration SHALL NOT assign the administrator role.
The administrator role SHALL permit access to the administration interface.
Roles SHALL NOT by themselves grant cross-account access.

#### Scenario: Attempt administrator registration
- **WHEN** a visitor submits administrator as the registration role
- **THEN** the system rejects the request without creating an administrator account

#### Scenario: Role does not grant another account's data
- **WHEN** an authenticated account acts with any of the three roles
- **THEN** its role alone does not grant access to another account's private data

### Requirement: Trusted local administrator assignment
The system SHALL allow a trusted operator with local server access to assign
the administrator role to an existing account without exposing that operation
as a public application function.

#### Scenario: Assign administrator role
- **WHEN** the local operator assigns administrator to an existing account
- **THEN** the account's recorded role becomes administrator

#### Scenario: Unknown account
- **WHEN** the local operator attempts to assign administrator to an unknown account
- **THEN** the operation fails visibly and changes no account

### Requirement: Trusted local password reset
The system SHALL allow a trusted operator with local server access to reset an
existing account's password without sending email. A successful reset SHALL
revoke all existing sessions for that account.

#### Scenario: Reset password
- **WHEN** the local operator resets an existing account's password
- **THEN** the new password authenticates and the old password and all prior sessions no longer authenticate

#### Scenario: Failed password reset
- **WHEN** the operator specifies an unknown account or an unacceptable new password
- **THEN** the operation fails visibly and changes neither credentials nor sessions

### Requirement: Protect credentials and sessions
The system SHALL store passwords using a password hashing scheme rather than
plaintext and SHALL protect session credentials from disclosure and
cross-site request forgery.

#### Scenario: Stored credentials
- **WHEN** an account is registered or its password is reset
- **THEN** the stored password value does not reveal the submitted password

#### Scenario: Forged state-changing request
- **WHEN** a cross-site request attempts a state-changing authenticated operation without the required protection
- **THEN** the system rejects the request without changing account or session state

### Requirement: Authentication failures are visible
The application SHALL distinguish a failed authentication request from a
successful login, including when the backend cannot be reached.

#### Scenario: Backend unavailable
- **WHEN** the application cannot complete a registration or login request
- **THEN** it shows an error and does not report the user as signed in
