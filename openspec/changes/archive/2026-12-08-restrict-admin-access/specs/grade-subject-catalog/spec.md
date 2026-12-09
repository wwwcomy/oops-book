# Spec Delta

## MODIFIED Requirements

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
