# grade-subject-catalog Specification

## Purpose

Provide a shared grade and subject catalog so signed-in users can navigate
their learning content by grade and subject.

## Requirements

### Requirement: Shared built-in catalog
The system SHALL provide one system-wide catalog containing grades 1 through
12 and exactly these built-in subjects: Chinese language, mathematics, English,
physics, chemistry, biology, history, and geography. Users SHALL NOT need
individual copies of this catalog.

#### Scenario: Catalog is shared across accounts
- **WHEN** signed-in users with different accounts browse the catalog
- **THEN** they receive the same grades and built-in subjects without per-account copies

#### Scenario: Catalog has all supported grades
- **WHEN** a signed-in user requests the catalog
- **THEN** grades 1 through 12 are returned exactly once in ascending order

### Requirement: Default grade-subject mappings
The system SHALL provide the agreed grade-specific subject mappings as a
simplified default inspired by mainland China, not as a claim about every
school's curriculum.

#### Scenario: Primary grades
- **WHEN** a user selects any grade from 1 through 6
- **THEN** exactly Chinese language, mathematics, and English are available

#### Scenario: Grade 7
- **WHEN** a user selects grade 7
- **THEN** exactly Chinese language, mathematics, English, biology, history, and geography are available

#### Scenario: Grade 8
- **WHEN** a user selects grade 8
- **THEN** exactly Chinese language, mathematics, English, physics, biology, history, and geography are available

#### Scenario: Grades 9 through 12
- **WHEN** a user selects any grade from 9 through 12
- **THEN** all eight built-in subjects are available

### Requirement: Authenticated read-only catalog access
The system SHALL allow authenticated accounts of any role to read the shared
catalog and SHALL reject requests without a valid session. It SHALL NOT expose
catalog modification operations in this change.

#### Scenario: Signed-in account requests the catalog
- **WHEN** a signed-in account requests the catalog
- **THEN** the system returns the shared grades and their associated subjects

#### Scenario: Session is invalid or revoked
- **WHEN** an unauthenticated, expired, or revoked session requests the catalog
- **THEN** the system rejects the request without returning the catalog

### Requirement: Browse catalog in both application areas
The application SHALL allow signed-in users to browse the catalog in the
practice area and administrators to browse the same catalog in the
administration area. On initial entry, no grade SHALL be selected; selecting a
grade SHALL display its associated subjects.

#### Scenario: First entry
- **WHEN** a signed-in user opens an area they are authorized to access
- **THEN** grades 1 through 12 are displayed and no grade or subject is selected

#### Scenario: Select a grade
- **WHEN** the user selects a grade in either area
- **THEN** the subjects associated with that grade are displayed

#### Scenario: Change selected grade
- **WHEN** the user changes the selected grade
- **THEN** the displayed subjects correspond to the newly selected grade and any previous subject selection is cleared

### Requirement: Subject selection placeholder
The application SHALL show the selected grade and subject and clearly state
that question functionality is not yet available when a user selects a subject.

#### Scenario: Select a subject
- **WHEN** the user selects a displayed subject in either area
- **THEN** the selected grade and subject are shown with a question-feature-unavailable message
- **AND** the application does not present an empty question list as an implemented feature

### Requirement: Visible catalog errors
The application SHALL distinguish catalog retrieval failures from an empty or
successfully loaded catalog and SHALL allow the user to retry.

#### Scenario: Catalog cannot be loaded
- **WHEN** a catalog request fails or its response is invalid
- **THEN** the application shows an error and a retry action rather than an empty catalog

#### Scenario: Session expires while browsing
- **WHEN** the catalog request is rejected because the session is no longer valid
- **THEN** the application requires login and does not display the catalog as authenticated

### Requirement: English catalog interface
The application SHALL display catalog-provided interface text and built-in
grade and subject names in English, with localization resources structured to
allow another language to be added later.

#### Scenario: Browse either area
- **WHEN** a signed-in user browses grades and subjects
- **THEN** the visible application labels and built-in names are in English
