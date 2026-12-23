# Phase 5 Security Lab Catalog

The backend seeds the following `is_isolated_security_lab=true` modules. All are intermediate, ~35 minutes, have an authorized boundary, objectives, prerequisites, starting scenario, expected outputs, hints/troubleshooting, evidence requirements, verification, cleanup, rubric, and version-dated references.

| Lab ID | Practice |
| --- | --- |
| LAB-BLUE-001 | Linux authentication log analysis |
| LAB-BLUE-002 | Failed login investigation |
| LAB-BLUE-003 | Suspicious activity detection |
| LAB-BLUE-004 | Event correlation and timeline |
| LAB-BLUE-005 | Incident response tabletop |
| LAB-BLUE-006 | Synthetic/local network traffic analysis |
| LAB-BLUE-007 | Basic detection engineering |
| LAB-NETSEC-001 | Firewall rule analysis |
| LAB-NETSEC-002 | Network segmentation |
| LAB-NETSEC-003 | Service exposure assessment |
| LAB-NETSEC-004 | Interpretation of hand-authored Nmap XML; no scan executed |
| LAB-NETSEC-005 | Offline synthetic PCAP investigation |
| LAB-WEB-001…008 | Authentication, authorization, input validation, safe XSS encoding demonstration, SQL query defense, file upload, session, and misconfiguration review |
| LAB-VULN-001 | Vulnerability management: asset inventory, validation, severity, prioritization, remediation, and retest |

Downloads are allowlisted. The PCAP contains two synthetic ICMP packets on RFC 5737 documentation addresses. The Nmap XML is hand-authored fixture output. Web cases are static synthetic review cards; they do not run an intentionally vulnerable server or execute XSS/SQLi payloads. No arbitrary shell is exposed.

Lab work, checklist claims, and analyst execution are separate. Completion requires explicit scores for every rubric criterion; scores feed a user-scoped Skill Matrix assessment. The UI/API still cannot independently prove an operational action was performed. Reports and evidence must label simulation, observation, and recommendation accurately.
