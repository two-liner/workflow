# Concept: <feature name>

- Status: draft | approved
- Research: none | code | hardware  – <one-sentence reason>  → research.md

## Goal

<What should the feature do? For whom / which use case? What is explicitly NOT part of it?>

## Requirements

<Either a table – or: "No formal requirements. Goal and constraints are the reference.">

| ID | Requirement (testable wording) | Type | Source | Status |
|---|---|---|---|---|
| REQ-1 | <…> | functional / non-functional | <ticket, specification, customer, derived> | valid |

Status: valid | changed (→ change log) | dropped (→ change log).
IDs are never reused, not even for dropped requirements.

## Constraints

<Hardware, timing, memory, real-time, existing interfaces, standards … – with references to research.md>

## Architecture

<Components, responsibilities, data flow. Where is the boundary to the hardware (HAL/interface),
so the logic above it can be tested without hardware?>

## Interfaces

<Public APIs, signatures/protocols, error codes – concrete enough for the concept check to verify against>

## Error handling

<Which errors can occur, how is each handled, what is reported?>

## Documentation impact

<Which documentation is affected (in-code API docs, README, manuals, changelog, external documents)
and which WP updates it – or: "No documentation affected." / "Project has no documentation.">

## Test strategy

<What is covered by unit tests, what only on hardware, what not at all – and why>

## Work packages

### WP-1: <title>

- Content: <what is implemented>
- Requirements: <REQ-1, REQ-3 | –>
- Acceptance criteria:
  - [ ] <testable criterion>
- Test type: unit | hw | none  – <hw: what is measured/observed and how; none: reason>
- Documentation: <what is updated in this WP | none>
- Depends on: –

### WP-2: <title>

- …

## Open points

- <question> – <who clarifies>

## Change log

| Date | Affects (WP/REQ/section) | Change | Reason | Source updated? |
|---|---|---|---|---|
