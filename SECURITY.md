# Security Policy

## Supported versions

Security fixes are applied to the latest commit on the active development branch. Competition snapshots and older commits are not maintained as separate supported releases.

## Reporting a vulnerability

Use GitHub’s private vulnerability reporting/security-advisory feature when it is enabled for the repository. If it is unavailable, contact the repository owner privately. Do not include credentials, personal data, or exploit details in a public issue.

Please include:

- Affected component and revision.
- Reproduction steps or a minimal proof of concept.
- Expected impact.
- Suggested mitigation, if known.

## Secret exposure

If a secret is committed, removing it from the latest files is not sufficient. Revoke or rotate it first, then use an approved history-rewrite process and coordinate any required force-push with collaborators. Run a history-aware secret scanner again before publication.

## Production warning

This project is a guest-first competition implementation. Authentication, authorization, session ownership, distributed rate limiting, formal retention controls, and an external security assessment are required before production use with untrusted users or real customer data.
