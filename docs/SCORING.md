# Scoring methodology — 0.2

The baseline must finish with pytest exit 0 and at least one passing test. A separate JUnit report is used to distinguish test outcomes from setup/collection errors. Killed: exit 1 with reported test failures and no reported errors. Survived: exit 0 with matching test counts, test identities, passed/skipped counts and skip identities. Changed collection/skip behavior, missing XML, unexpected exits and setup/collection errors are execution errors (conservative classification). A timed-out or cancelled mutant is not counted as killed.

Not covered: mutation begins on an executable statement line not recorded in an otherwise measured source file, and the replaced expression is single-line. Other candidates run normally. Line coverage is not expression-level coverage. Invalid: changed source does not compile.

Eligible = killed + survived + not covered. Score = 100 × killed / eligible, rounded to two decimals; null if eligible is zero. Other classifications are visible but excluded. Omitted candidates, cancellation and unresolved outcomes make evidence partial. Scores are not guarantees of correctness. Equivalent mutants and flaky tests remain unresolved research challenges. Compare only like-for-like configurations and source snapshots. A report does not distinguish maliciously manipulated test output.
