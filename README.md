<div align="center">

# Krishna Puri

**Systems engineering · post-quantum security · AI safety infrastructure**

[GitHub](https://github.com/humoge7502) · [LinkedIn](https://www.linkedin.com/in/krishna-puri-3a9bba432) · [Automation & evidence](https://github.com/humoge7502/humoge7502/blob/main/ROADMAP.md)

</div>

I build systems where correctness matters more than presentation: transactional
infrastructure, cryptographic migration workflows, and deterministic safety
boundaries around AI. My work is concentrated in Python and TypeScript, with
Kotlin for Android and SQL-backed systems underneath.

This profile keeps its claims close to evidence. The repository links below lead
to the implementation, tests, and CI configuration; the achievement and
contribution claims point to the live audit records maintained in this
repository.

## Focus areas

- **Post-quantum readiness** — cryptographic inventory, migration planning, and
  tamper-evident attestations.
- **Reliable infrastructure** — transactional money paths, telemetry pipelines,
  and protocol gateways with race-focused tests.
- **AI safety and control planes** — deterministic authorization and clinical
  guardrails around probabilistic models.
- **Local-first privacy** — browser-side redaction and data minimization without
  uploading sensitive documents.
- **Reproducible research** — carefully scoped evaluation and validity audits,
  including negative and null results.

## Featured Projects

### [Q-Trust](https://github.com/humoge7502/q-trust)

Post-quantum cryptography migration and attestation protocol. The system scans
cryptographic estates into CBOMs, scores migration exposure against NIST and
CNSA guidance, plans migration work with a graph model, and anchors
tamper-evident attestations on Base L2.

`Python` · `TypeScript` · `Solidity` · `CycloneDX` · `PostgreSQL` · `Foundry`

### [VoltHub-CSMS](https://github.com/humoge7502/VoltHub-CSMS)

An EV charging management platform built around two deliberately separate
engines: Oracle 23ai for billing and reservation integrity, and TimescaleDB for
high-volume telemetry. An OCPP 1.6J gateway drives a simulated charger fleet,
with CI designed to exercise both database paths.

`JavaScript` · `Next.js` · `Oracle 23ai` · `TimescaleDB` · `OCPP 1.6J`

### [MediSaathi](https://github.com/humoge7502/MediSaathi)

A closed-loop medication guardian with a deterministic safety plane and a
grounded copilot. The model reads and explains; explicit rules decide. It is
designed as an information layer, not a replacement for clinical judgment.

`TypeScript` · `Python` · `Next.js` · `FastAPI` · `Clinical safety`

### [AegisTrace](https://github.com/humoge7502/aegistrace)

Continuous execution attestation and runtime causal-trust provenance for
autonomous agents. The project explores how an agent's actions can remain
inspectable after the model that proposed them is gone.

`Python` · `Attestation` · `Provenance` · `AI agents`

### [AgentPassport](https://github.com/humoge7502/agentpassport)

Portable identity and evidence-backed, capability-conditioned reputation for
autonomous agents. Built around the idea that an agent's authorization should
depend on verifiable history rather than self-asserted claims.

`Python` · `Cryptography` · `Identity` · `Reputation`

### [Sanjeevani](https://github.com/humoge7502/sanjeevani)

Governed recovery for pharmaceutical supply networks: backend-enforced human
approval, deterministic network-impact analysis, SAP-shaped execution, and a
hash-chained audit ledger for every decision.

`Python` · `FastAPI` · `React` · `Supply chain` · `Human-in-the-loop`

### More work

- [RedactLocal](https://github.com/humoge7502/redactlocal) — client-side PDF
  redaction that deletes text instead of covering it.
- [IntentGuard](https://github.com/humoge7502/IntentGuard) — runtime
  authorization for autonomous agents: the model proposes, deterministic
  enforcement decides.
- [EEG Cross-Domain](https://github.com/humoge7502/eeg-crossdomain) —
  zero-shot cross-paradigm EEG transfer with permutation and equivalence
  audits.
- [Q-Trust Validity Audit](https://github.com/humoge7502/qtrust-validity-audit)
  — a reproducibility audit of two post-quantum migration benchmarks.

## Open Source

I contribute focused changes with tests and a clear rationale. Seven pull
requests are merged in another maintainer's repository,
[OrbitDeck](https://github.com/dev25bansal-ops/OrbitDeck), covering collaboration
lanes, secret-material hygiene, fixed-step battery and thermal simulation, and
Unity review work.

At the **2026-12-28 audit**, GitHub indexed **138 merged authored pull
requests**; a `reviewed-by` search returned **20 pull requests** I reviewed.
Most of those merges are maintenance in repositories I own; the seven OrbitDeck
merges are the external contribution record I would point to first.

The contribution pipeline and verification rules are documented in
[CONTRIBUTION_TRACKER.md](https://github.com/humoge7502/humoge7502/blob/main/CONTRIBUTION_TRACKER.md).
Discovery is automated; implementation, testing, and review are not.

## Verified Achievements

The following badges are currently visible on my
[GitHub achievements page](https://github.com/humoge7502?tab=achievements):

| Achievement | Current tier |
| --- | --- |
| Pull Shark | Silver (`x3`) |
| Pair Extraordinaire | Default |
| YOLO | Earned |
| Quickdraw | Earned |

These are GitHub-managed awards, not self-assigned labels. The full landscape,
known gaps, and safe next steps are tracked in
[ACHIEVEMENT_TRACKER.md](https://github.com/humoge7502/humoge7502/blob/main/ACHIEVEMENT_TRACKER.md).
The tracker deliberately does not treat retired, experimental, staff-only, or
paid badges as freely obtainable.

## GitHub Activity

<div align="center">

<img height="150" src="https://github-profile-summary-cards.vercel.app/api/cards/stats?username=humoge7502&theme=github_dark" alt="GitHub profile statistics" />
<img height="150" src="https://github-profile-summary-cards.vercel.app/api/cards/repos-per-language?username=humoge7502&theme=github_dark" alt="Repository languages" />

</div>

The contribution graph records both public and private work. For a reproducible
snapshot of repository quality, current open work, and CI status, see the
generated [profile audit](https://github.com/humoge7502/humoge7502/blob/main/PROFILE_AUDIT.md).

## Toolbox

**Languages:** Python · TypeScript · JavaScript · Kotlin · SQL

**Systems:** FastAPI · Next.js · React · PostgreSQL · TimescaleDB · Oracle 23ai
· Docker · OCPP 1.6J

**Security and delivery:** CBOM / CycloneDX · GitHub Actions · OpenSSF
Scorecard · dependency review · secret scanning · deterministic test gates

## Current work

- Hardening the OCPP gateway and keeping the transactional and telemetry paths
  independently testable.
- Extending Q-Trust's cryptographic inventory and migration-attestation
  coverage.
- Improving the evidence quality of the automated profile and contribution
  audits in this repository.
- Looking for well-scoped Python/TypeScript contributions where a tested fix is
  more useful than another drive-by change.

## Connect

I am open to engineering roles and research collaborations involving secure
infrastructure, AI control planes, and post-quantum migration.

The best route is [LinkedIn](https://www.linkedin.com/in/krishna-puri-3a9bba432)
or a GitHub issue on the relevant repository. For security-sensitive reports,
please use the repository's private vulnerability reporting channel rather than
a public issue.

---

<sub>Profile claims are kept in sync with the public
<a href="https://github.com/humoge7502/humoge7502/blob/main/PROFILE_AUDIT.md">audit record</a>.
The automation in <code>automation/</code> runs read-only checks and does not
submit contributions, merge changes, or spend money.</sub>
