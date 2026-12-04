# application-shell Specification

## Purpose

Provide a minimal English-language application shell that separates student practice and parent management entry points and communicates the backend service status.

## Requirements

### Requirement: Separate application entry points
The application SHALL provide distinct entry points for the practice interface and the management interface within one application.

#### Scenario: Open either entry point
- **WHEN** a user opens the practice or management entry point directly
- **THEN** the application displays the corresponding placeholder interface and navigation to the other entry point

### Requirement: English interface
The application SHALL display its bootstrap navigation, placeholder content, and service status in English.

#### Scenario: View a bootstrap page
- **WHEN** a user opens either entry point
- **THEN** the visible application-provided text is in English

### Requirement: Backend status feedback
The application SHALL request the backend service health status and visibly distinguish a successful response from an unavailable or unsuccessful response.

#### Scenario: Backend responds successfully
- **WHEN** the health request succeeds with the expected response
- **THEN** the application displays that the backend service is available

#### Scenario: Backend is unavailable or responds unexpectedly
- **WHEN** the health request fails or its response does not match the expected health contract
- **THEN** the application displays that the backend status could not be confirmed, rather than reporting success
