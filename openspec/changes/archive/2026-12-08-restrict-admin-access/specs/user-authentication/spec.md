# Spec Delta

## MODIFIED Requirements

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
