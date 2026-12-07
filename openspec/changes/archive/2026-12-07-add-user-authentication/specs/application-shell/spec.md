# Application Shell Delta

## MODIFIED Requirements

### Requirement: Separate application entry points
The application SHALL provide distinct entry points for the practice interface
and the management interface within one application. Both entry points SHALL
require an authenticated session.

#### Scenario: Open either entry point
- **WHEN** a signed-in user opens the practice or management entry point directly
- **THEN** the application displays the corresponding placeholder interface and navigation to the other entry point

#### Scenario: Open either entry point without a session
- **WHEN** an unauthenticated user opens the practice or management entry point directly
- **THEN** the application directs the user to the login page rather than displaying the protected entry point

#### Scenario: Session status cannot be determined
- **WHEN** the application cannot confirm the session because the backend is unavailable or responds unexpectedly
- **THEN** it displays an error rather than displaying the protected entry point or claiming the user is signed in

### Requirement: English interface
The application SHALL display its bootstrap navigation, placeholder content,
service status, and authentication interface in English.

#### Scenario: View a bootstrap page
- **WHEN** a signed-in user opens either entry point
- **THEN** the visible application-provided text is in English

#### Scenario: View an authentication page
- **WHEN** a user opens the login or registration page
- **THEN** the visible application-provided text is in English
