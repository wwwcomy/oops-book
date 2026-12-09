# Spec Delta

## Purpose

Enable each signed-in account to collect and revisit its own manually entered
mistakes from existing schoolwork.

## ADDED Requirements

### Requirement: Personal mistake records
The system SHALL allow a signed-in account to manually create, view, edit, and
delete its own mistake records. A manually entered record SHALL be treated as a
mistake without automatically judging its original answer.

#### Scenario: Record a mistake
- **WHEN** a signed-in user submits a valid mistake record
- **THEN** the system saves it for that account and makes it available in the user's practice area

#### Scenario: Duplicate question text
- **WHEN** a user submits a valid question with the same text as another record
- **THEN** the system saves a separate mistake record without deduplicating it

#### Scenario: No automatic wrongness check
- **WHEN** a user supplies an optional original answer
- **THEN** the system saves it without deciding whether it differs from the reference answer

### Requirement: Owner-scoped access
The system SHALL enforce ownership on every mistake operation on the server.
No account, including an administrator, SHALL obtain another account's records
solely by virtue of its role or by knowing a record identifier.

#### Scenario: Another account requests or changes a record
- **WHEN** a signed-in account requests, edits, deletes, or attempts to restore another account's record
- **THEN** the operation is rejected without disclosing or modifying that record

#### Scenario: No valid session
- **WHEN** a request to read or change mistakes has no valid session
- **THEN** the system rejects the request without exposing or changing records

### Requirement: Grade and subject classification
Each mistake SHALL belong to exactly one grade and one subject that form a
valid combination in the shared catalog. A user SHALL be able to change this
classification when editing.

#### Scenario: Valid classification
- **WHEN** a user saves a mistake with a grade and subject associated in the catalog
- **THEN** the mistake appears under that grade and subject in the user's list

#### Scenario: Move a mistake
- **WHEN** the owner changes a mistake to another valid grade and subject
- **THEN** it no longer appears in the old classification and appears in the new classification

#### Scenario: Invalid combination
- **WHEN** a user submits a grade and subject that are not associated in the catalog
- **THEN** the system rejects the save without changing the record

### Requirement: Text question information
Every mistake SHALL have a nonempty plain-text question and a required reference
answer appropriate to its type. An explanation and source SHALL be optional
plain text. Original wrong answers SHALL be optional; fill-in answers SHALL be
recorded per blank.

#### Scenario: Optional information omitted
- **WHEN** a user saves a valid question and reference answer without an original answer, explanation, or source
- **THEN** the system saves the mistake successfully

#### Scenario: Required information missing
- **WHEN** a user submits a question with missing or empty required question or reference answer information
- **THEN** the system rejects the save without changing existing data

#### Scenario: User-provided language
- **WHEN** a user enters question or answer text in Chinese or another language
- **THEN** the system preserves and displays the entered text

### Requirement: Choice and true-false formats
The system SHALL support single choice, multiple choice, and true/false
questions. Choice questions SHALL have at least two user-editable options;
single choice SHALL have exactly one correct option and multiple choice SHALL
have one or more correct options.

#### Scenario: Flexible options
- **WHEN** a user adds or removes options while editing a choice question
- **THEN** the user can save it if at least two options and the required valid correct selections remain

#### Scenario: Invalid correct selections
- **WHEN** a choice question has no correct selection, an invalid selection, or more than one correct selection for single choice
- **THEN** the system rejects the save without changing existing data

#### Scenario: Choice original answer
- **WHEN** a user records the original answer for a choice question
- **THEN** it is saved as optional free text rather than requiring selected options

#### Scenario: True-false answer
- **WHEN** a user saves a true/false question
- **THEN** exactly one of true or false is required as its reference answer

### Requirement: Fill-in format
The system SHALL support one or more ordered blanks, each with one required
reference answer and an optional original wrong answer. The user SHALL write
blank spaces in the question text and enter answers in left-to-right order.

#### Scenario: Multiple blanks
- **WHEN** a user saves a fill-in question with multiple answers
- **THEN** each reference answer and any original wrong answer is preserved in the entered blank order

#### Scenario: Missing blank reference answer
- **WHEN** any blank has no reference answer
- **THEN** the system rejects the save without changing existing data

#### Scenario: Free-text blank positions
- **WHEN** a user writes blank spaces in the question text
- **THEN** the system does not automatically detect their positions or validate their number against the answer entries

### Requirement: Text-response formats
The system SHALL support short-answer, translation, and correction questions
as distinct types with a required plain-text reference answer. For correction
questions, the reference answer SHALL be the complete corrected text.

#### Scenario: Save a translation or short answer
- **WHEN** a user saves a valid translation or short-answer question
- **THEN** its selected type and reference answer are preserved

#### Scenario: Save a correction
- **WHEN** a user saves a correction question
- **THEN** the reference answer contains the complete corrected text provided by the user

### Requirement: Safe question-type changes
The application SHALL allow an owner to change a mistake's question type after
warning that incompatible type-specific content will be cleared. The change
SHALL not affect stored data until the edit is successfully saved.

#### Scenario: Confirm a type change
- **WHEN** the user confirms a new question type
- **THEN** incompatible type-specific content is cleared from the edit form and common information is retained

#### Scenario: Cancel an edit
- **WHEN** the user cancels an edit after changing the question type
- **THEN** the previously saved question remains unchanged

#### Scenario: Save a type change
- **WHEN** the user saves the changed type with valid required information
- **THEN** the updated record contains the new type and its valid answer

### Requirement: Practice-area browsing
The application SHALL show the owner's active mistakes for the selected grade
and subject in the practice area. The list SHALL show question text and type
without displaying answers; opening a record SHALL show its answer and optional
information.

#### Scenario: Browse a populated classification
- **WHEN** a user selects a grade and subject with active mistakes
- **THEN** the list shows only that user's active mistakes in that classification without showing answers

#### Scenario: Browse an empty classification
- **WHEN** the selected grade and subject have no active mistakes for the user
- **THEN** the application shows an empty state and allows the user to add a mistake

#### Scenario: Open a mistake
- **WHEN** the owner opens an active mistake
- **THEN** its reference answer and any recorded original answer, explanation, and source are displayed

### Requirement: Recycle bin and restore
Deleting an active mistake SHALL move it into the owner's unified recycle bin.
The owner SHALL be able to restore it for 30 days after deletion. The bin SHALL
identify each mistake's grade and subject.

#### Scenario: Delete a mistake
- **WHEN** the owner deletes an active mistake
- **THEN** it is removed from active lists and appears in the owner's recycle bin with its grade and subject

#### Scenario: Restore before expiry
- **WHEN** the owner restores a recycled mistake before 30 days have elapsed
- **THEN** it returns to the active list under its saved grade and subject with its content intact

#### Scenario: Delete again after restoring
- **WHEN** the owner deletes a restored mistake again
- **THEN** a new 30-day recycle period starts from the new deletion

### Requirement: Permanent logical deletion
The system SHALL treat a recycled mistake as permanently deleted when 30 days
have elapsed or when its owner confirms early permanent deletion. Permanently
deleted records SHALL remain stored, SHALL NOT appear in application responses
for any account, and SHALL NOT be restorable through the application.

#### Scenario: Recycle period expires
- **WHEN** 30 days have elapsed since a mistake was moved to the recycle bin
- **THEN** it is no longer visible in the bin or restorable, even if the application was not running at the deadline
- **AND** its stored data is not physically deleted

#### Scenario: Confirm early permanent deletion
- **WHEN** the owner confirms permanent deletion of a recycled mistake before expiry
- **THEN** it becomes permanently deleted and is no longer visible or restorable through the application

#### Scenario: Cancel early permanent deletion
- **WHEN** the owner cancels the permanent-deletion confirmation
- **THEN** the mistake remains in the recycle bin until restored or expired

#### Scenario: Direct access to permanently deleted records
- **WHEN** any account attempts to read, change, or restore a permanently deleted record by identifier
- **THEN** the system rejects the operation without disclosing the record

### Requirement: Visible operation failures
The application SHALL report validation, network, and server failures without
claiming that a mistake operation succeeded or presenting a failed list as empty.

#### Scenario: Save fails
- **WHEN** a mistake cannot be saved
- **THEN** the application shows an error and preserves the user's unsaved input for correction or retry

#### Scenario: List fails
- **WHEN** the active list or recycle bin cannot be loaded
- **THEN** the application shows an error and a retry action rather than an empty state
