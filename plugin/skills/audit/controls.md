# Certification readiness checklist

Each line: `- [ ] control — evidence: <path, link or "owner to provide">`. Tick a line only with
evidence an auditor could inspect. Most of these are about how the organization runs, so the
owner supplies them; the audit pre-fills what the repositories show.

## Governance and policies (SOC 2 CC1, CC2, CC5; ISO 27001 clauses 4-10, Annex A.5)

- [ ] Information security policy, approved and dated, reviewed yearly
- [ ] Scope of the system (products, repositories, cloud accounts, people) written down
- [ ] Named owner of security; roles and responsibilities
- [ ] Acceptable use, access control, cryptography, data retention and deletion policies
- [ ] Statement of Applicability: each of the 93 Annex A controls marked applicable or not, with the reason (ISO 27001)
- [ ] Internal audit and a management review, with minutes (ISO 27001 clauses 9-10)

## Risk (SOC 2 CC3, CC9; ISO 27001 clause 6, A.5.19-23)

- [ ] Risk register: threats, likelihood, impact, owner, treatment, reviewed at least yearly
- [ ] Vendor and sub-processor list (hosting, payments, auth, email, AI providers) with their SOC 2 or ISO reports on file
- [ ] Data processing agreements where personal data leaves the company

## People (SOC 2 CC1; ISO 27001 A.6)

- [ ] Background checks and signed confidentiality agreements where the law allows
- [ ] Security awareness training on joining and yearly, with completion records
- [ ] Onboarding and offboarding checklists; access removed on the day someone leaves

## Access (SOC 2 CC6; ISO 27001 A.5.15-18, A.8.2-5)

- [ ] Single sign-on or enforced MFA on GitHub, cloud, payments, email and admin consoles
- [ ] Least privilege: who has production and admin access, and why
- [ ] Access reviews every quarter, with the record of what was removed
- [ ] Branch protection on default branches: required review, required checks, no force push
- [ ] Secrets in a secrets manager; rotation procedure for keys and tokens

## Change management (SOC 2 CC8; ISO 27001 A.8.25-33)

- [ ] Every production change goes through a reviewed pull request with passing checks (the handoff files, review verdicts and PRs are the evidence)
- [ ] Separate development, staging and production environments; no production data in development
- [ ] Emergency change (hotfix) procedure, reviewed after the fact

## Operations and monitoring (SOC 2 CC4, CC7, A1; ISO 27001 A.8.6-16, A.5.24-30)

- [ ] Centralized logs with retention, and alerts on security events
- [ ] Vulnerability management: dependency and image scanning in CI, patch deadlines by severity
- [ ] Penetration test by an independent firm at least yearly, findings tracked to closure
- [ ] Incident response plan with roles, contacts and customer notification; one tabletop exercise a year
- [ ] Backups encrypted, restore tested and recorded; business continuity and disaster recovery plan (SOC 2 A1)
- [ ] Uptime monitoring on `/health` and `/ready`; status page or customer notice process

## Confidentiality and privacy (SOC 2 C1, P; ISO 27001 A.5.33-34)

- [ ] Data classification; where personal and payment data lives
- [ ] Encryption at rest and in transit, with key management
- [ ] Privacy notice; data subject requests (access, deletion) handled within the legal deadline
- [ ] Payments handled by the processor so card data never touches the system (keeps PCI scope small)

## AI management (ISO/IEC 42001; OWASP Top 10 for LLMs)

- [ ] AI policy and an inventory of AI systems, models and providers in use
- [ ] AI risk and impact assessment for each AI feature (users, misuse, bias, failure)
- [ ] Human oversight for high-impact or destructive agent actions; confirmation recorded
- [ ] Model and provider shown on AI outputs; token and cost accounting
- [ ] Prompt injection and data leakage tests; provider data-use terms reviewed

## Accessibility (WCAG 2.2 AA; VPAT 2.5)

- [ ] Automated checks (axe, Lighthouse) in CI with zero serious violations
- [ ] Manual keyboard-only pass of every main flow
- [ ] Screen reader pass (VoiceOver and NVDA) of every main flow
- [ ] Accessibility Conformance Report (VPAT 2.5) written from the audit

## Application security verification (OWASP ASVS Level 2)

- [ ] Threat model of the main flows (sign-in, payments, data export, admin)
- [ ] ASVS Level 2 requirements walked through, each marked met, not met or not applicable
- [ ] Independent penetration test against ASVS Level 2

## Supply chain (SLSA Level 1)

- [ ] Builds run in CI from a script in the repository, not on a laptop
- [ ] Build provenance generated for each release (what source, what builder, what output)
- [ ] Lockfiles committed, Docker base images pinned, SBOM produced per release
- [ ] SHA-256 checksums published for install scripts, binaries and releases
