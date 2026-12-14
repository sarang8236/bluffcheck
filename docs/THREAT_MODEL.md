# Threat model

Assets: source files, local credentials, report data, workstation integrity and CPU/disk availability. Trust boundary: one local user and trusted code. The Python subprocess is not a sandbox. Malicious code can read/write accessible files, launch processes or make network requests. Do not execute it. Temporary copies and environment allowlisting are accidental-exposure mitigations, not hostile-code controls.

Implemented mitigations: explicit trust acknowledgement, default loopback bind, Host and Origin validation, custom request header for writes, UUID report lookup, escaped UI output, fixed static asset allowlist, scope containment, symlink skipping, bounded worker count, timeout and Unix process-group kill on cancellation, no external AI or hosted execution. No authentication: all local users/processes with access to the port may access it. Reports may contain private data.

Before any hosted release: strong isolated worker boundary (review gVisor or microVMs), least privilege, egress restrictions, resource limits, safe archive extraction, dependency policy, secrets separation, tenant authorization, rate limits, audit events, retention, incident response and independent review. Docker alone is not enough.


## 1.0.0 local controls

Malformed loopback authorities, cross-site API fetches, oversized write payloads, unexpected report IDs and linked report files are rejected. The dashboard sends a restrictive script CSP and no-store headers; external connections from dashboard scripts are disallowed. History skips malformed records. Atomic writes avoid a shared temporary filename. CSV export neutralizes common formula prefixes including leading whitespace. Completed job metadata is pruned at new-job creation. These measures reduce accidental exposure and common browser-origin attacks; they do not isolate executable Python, bound all resource consumption, or secure a multi-user host.

## 1.0.1 patch

Ambiguous local-request headers are rejected, interactive CDN-dependent developer documentation is disabled, and basic stored-report shape and numeric fields are validated. These are limited defensive measures for trusted local use. They do not introduce authentication, hostile-code isolation or a public deployment capability.
