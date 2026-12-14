# Proposed SaaS schema (not implemented)

```mermaid
erDiagram
  USER ||--o{ MEMBERSHIP : joins
  WORKSPACE ||--o{ MEMBERSHIP : contains
  WORKSPACE ||--o{ REPOSITORY : owns
  REPOSITORY ||--o{ ANALYSIS : receives
  ANALYSIS ||--o{ MUTANT : classifies
  ANALYSIS ||--o{ REPAIR : proposes
  WORKSPACE ||--o{ BENCHMARK : runs
  BENCHMARK ||--o{ PARTICIPANT : compares
  WORKSPACE ||--o{ USAGE : tracks
  WORKSPACE ||--o{ AUDIT_EVENT : records
```

Future PostgreSQL tables should use UUID primary keys, timestamps, foreign keys, unique membership keys and workspace authorization at all read/write boundaries. Add migrations, retention and deletion workflows before enabling accounts. Current version stores JSON locally, not SQL tables.
