# Security Lab Isolation and Safety

- Use only NEXUS static fixtures, localhost, or learner-owned Host-Only VMs explicitly named in a lab. No public or third-party system is in scope.
- Do not run network scans, password attacks, exploit payloads, or arbitrary commands against remote targets. The Nmap exercise interprets a synthetic XML file and performs no scan.
- The PCAP fixture is synthetic and offline. For any learner-generated capture, select only an owned loopback/Host-Only adapter and avoid unrelated user data.
- Web security examples are static case/code-review material. XSS strings are not executed; SQL injection is discussed from code snippets, not tested against a live database.
- Evidence uses the existing authenticated upload API with CSRF, size/type/magic validation, generated storage names, checksums and ownership checks. Do not upload credentials, tokens, or personal data.
- A scope acknowledgment is required before evidence upload/completion. A checked box records analyst attestation only; it is not proof of execution.
- Save evidence needed for a finding, clean disposable fixtures/VM snapshots, and record actions that were simulated or recommended.
- Stop if the target, adapter, dataset, or expected scope differs from the lab description.
