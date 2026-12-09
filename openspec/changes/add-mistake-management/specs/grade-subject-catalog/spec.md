# Spec Delta

## MODIFIED Requirements

### Requirement: Subject selection placeholder
The application SHALL show the selected grade and subject when a user selects
a subject. In the practice area it SHALL display the user's mistake list; in
the administration area it SHALL state that question functionality is not
yet available.

#### Scenario: Select a subject
- **WHEN** an administrator selects a displayed subject in the administration area
- **THEN** the selected grade and subject are shown with a question-feature-unavailable message
- **AND** the application does not present an empty question list as an implemented feature

#### Scenario: Select a subject in practice
- **WHEN** a signed-in user selects a displayed subject in the practice area
- **THEN** the application displays the user's active mistakes for the selected grade and subject
