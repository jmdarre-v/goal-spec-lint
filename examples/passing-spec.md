# Example goal: add a dark mode toggle

Owner: Sam
SHA-256: printed by check_spec.py and repeated in the goal line.

## Purpose
Let readers switch the site to a dark theme.

## Constraints
- No new dependencies.

## Do
1. Add a toggle to the header that flips a `data-theme` attribute on `<html>`.
2. Store the choice in localStorage and read it on load.

## Silence map
- No stored choice: follow the operating system setting.
- Storage blocked: the toggle still works for the current page.

## Decisions not from the owner
None.

## Tests
- Toggle flips the attribute at 375 and 1440 pixels wide.

## Out of scope
- Per-page themes.
