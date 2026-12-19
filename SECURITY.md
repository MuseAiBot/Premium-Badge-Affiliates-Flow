# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |

## Reporting a vulnerability

Report privately to the repository owner (Git-FED) through the platform's
private vulnerability reporting, if enabled, or by direct contact. Do not
open a public issue for a security problem.

Please include: what you found, where, how to reproduce it, and the impact
you believe it has. You will get an acknowledgement before any public
disclosure.

## Scope notes for this project

- This repository is a specification, catalog, and static page. It holds no
  credentials, no payment data, and no user data.
- Badge unlocks must be verified server-side at each surface's source of
  truth. Client-writable unlocks are a security bug, not a feature.
- Payment state comes only from the fedpromptly.com/shop payment webhook
  and order database. Anything else claiming "subscribed" is untrusted.
- Farming, self-action inflation, and deleted-content counting are treated
  as integrity bugs and fixed like security issues.
