# application-shell Specification

## Purpose

Provide a minimal English-language application shell that separates student practice and parent management entry points and communicates the backend service status.

## Requirements

### Requirement: Separate application entry points
The application SHALL provide distinct entry points for the practice interface
and the system administration interface within one application. Both entry
points SHALL require an authenticated session. The administration interface
SHALL be available only to accounts with the administrator role.

#### Scenario: Open either entry point
- **WHEN** a signed-in account opens an entry point it is authorized to access
- **THEN** the application displays the corresponding interface with grade and subject catalog browsing
- **AND** an administrator can navigate between the two entry points

#### Scenario: Ordinary account uses practice
- **WHEN** a signed-in parent or student opens the practice interface
- **THEN** the application displays the practice interface without an administration navigation entry

#### Scenario: Ordinary account visits administration
- **WHEN** a signed-in parent or student opens the administration entry point directly
- **THEN** the application displays an access-denied message instead of administration content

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

### Requirement: Backend status feedback
The application SHALL request the backend service health status and visibly distinguish a successful response from an unavailable or unsuccessful response.

#### Scenario: Backend responds successfully
- **WHEN** the health request succeeds with the expected response
- **THEN** the application displays that the backend service is available

#### Scenario: Backend is unavailable or responds unexpectedly
- **WHEN** the health request fails or its response does not match the expected health contract
- **THEN** the application displays that the backend status could not be confirmed, rather than reporting success
