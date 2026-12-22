# Development decisions / prompts
- Use a section-aware PDF parser; keep tables intact and retrieve the top four cosine matches plus explicitly linked prerequisite/exception sections. Extract numerical rule parameters from the retrieved text.
- Build a read-only PostgreSQL adapter and a separately labeled local SQLite adapter for credential-free verification. Use parameterized customer predicates.
- Compute fees/refunds with Decimal and date arithmetic with datetime. Check the expected facts only in the isolated test harness.
- Investigate T7's excessive product selection; remove subset-only product term matches. Investigate T14's route conflict; require word boundaries for damage terms.
- Produce and inspect actual local outputs, test log, T12 trace, and standalone notebook. Mark live runs not executed if credentials are unavailable.

These are the development instructions used in the ChatGPT coding workspace, not a transcript of a separate Codex session.
