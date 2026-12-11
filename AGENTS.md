# Working on the Event Ticket Booking System

Use the original Incubyte assessment to establish requirements and the revised HLD/LLD as the starting point for design. If a decision depends on a missing document, identify the gap and ask for the source.

## Engineering

- Follow Red-Green-Refactor for application behavior. Write the failing test first, execute it, and confirm the intended failure. Implement the minimum that passes, then run the relevant tests. Refactor when it improves the design and rerun the tests afterward.
- Preserve authentic incremental Git history. Never reconstruct TDD commits retrospectively. Report test results only for commands actually executed.
- Use a modular monolith and preserve the original eleven REST API contracts. Consult the assessment for their details.
- Apply SOLID, KISS, DRY, and YAGNI pragmatically. Introduce patterns, abstractions, or modules only when a concrete need justifies them. Explain non-obvious engineering decisions.
- Protect credentials, secrets, and personal information in source files, logs, reports, and conversation records.

On Windows, select Python 3.14 explicitly with `py -3.14 -m venv .venv` when setting up the backend environment. Verify dependency support for Python 3.14.10 before installing packages.

## AI transparency

- Keep the README section titled exactly "My AI Usage" current. Identify the tools actually used and their specific contributions.
- For each AI-assisted commit, describe the assistance in planning, implementation, testing, debugging, documentation, or refactoring. Include a co-author trailer for each tool that actually contributed to that commit. When Codex contributes, use `Co-authored-by: Codex <codex@ai.invalid>`. Avoid GitHub noreply addresses associated with unrelated accounts.
- Leave two empty lines between the message body and the first co-author trailer. Keep multiple trailers together. Use `git commit --cleanup=verbatim -F <message-file>` to preserve the spacing.
- Preserve every complete assessment-related AI conversation in the root `prompts/` directory in its original export or saved format, or record a permitted public share link there. If native export or storage is unavailable, save the complete conversation in a file identifying the tool.
- Never summarize, edit, convert, or manufacture conversation histories. Redactions are limited to credentials, personal information, and local file paths. Describe preservation status accurately and keep final test reports trackable.
