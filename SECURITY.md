# Security policy

BluffCheck 1.0.1 is local-only and requires trusted code. Do not expose its web server to the Internet. Do not analyze unknown repositories, archives or dependencies. Report security problems privately to the project maintainer once a repository is established; do not post exploit details publicly. A targeted code review and regression checks were performed for 1.0.1; no independent security audit or comprehensive dependency advisory scan has been completed. See docs/THREAT_MODEL.md.

## Arena model and execution boundary

Arena is trusted-local like the existing engine. Imported and generated tests can execute arbitrary code. Review generated code before importing it; explicit direct-execution consent is optional, not a sandbox. Local model requests require separate consent, use a fixed loopback address, disable proxies/redirects and send source/specification to the Ollama daemon. The daemon may use cloud-backed models; configure it for local-only use if required. Do not share private code with external models without permission. JSON/manifest exports contain source and tests; CSV labels are escaped against common spreadsheet formula prefixes.

## 1.0.0 hardening

The local UI restricts scripts, connections and framing with CSP; write requests require the existing custom header; non-loopback or malformed Host authorities and cross-site API requests are rejected. Write request bodies are capped at 2 MiB. The CLI ignores forwarded proxy headers. The interactive FastAPI documentation routes are disabled in 1.0.1, removing their external CDN assets and CSP exception. The raw `/openapi.json` remains available locally. Duplicate Host, Origin and local authorization headers are rejected. Malformed or non-finite report fields are rejected.

These controls are not authentication or hostile-code isolation. Local processes can access the port. Never publish or reverse-proxy the execution API, even with a free hosting tier. For portfolio hosting publish a static read-only presentation with sanitized precomputed example data, clearly identified as demo evidence. Users can download the local tool.

Only use projects, test suites, dependencies and AI-generated code you have reviewed and trust. Do not include `.venv`, real reports, secrets, or private source in GitHub. Review all staged changes before publishing.
