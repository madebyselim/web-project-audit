# Severity, Confidence, Scoring, and Release Gates

## 1. Severity definitions

| Severity | Definition | Typical response |
|---|---|---|
| Critical | Active or readily exploitable severe compromise, major unauthorized data access, catastrophic data integrity issue, or essential core flow completely unavailable | Block release; contain and fix immediately |
| High | Important workflow failure, significant security/privacy risk, broad functional degradation, or serious performance/reliability issue | Fix before release unless explicitly risk-accepted by owner |
| Medium | Material but bounded defect, partial workflow failure, or notable quality issue with a workaround | Prioritize and schedule; may be release condition |
| Low | Limited impact, edge-case defect, or minor technical debt | Fix when practical |
| Informational | Observation, improvement opportunity, or best-practice note without demonstrated defect | No release block by itself |

How to choose: rate the realistic worst outcome, then adjust for who can trigger it, how many users it affects, and whether a workaround exists. If two levels both fit, choose the lower one and explain what would raise it.

Examples:

| Situation | Severity |
|---|---|
| Any visitor can read all customers' orders | Critical |
| A logged-in user can edit another user's profile, or read another customer's invoice | High; Critical if anyone can sign up and the data is sensitive or easy to collect in bulk |
| Anyone can mark an order as paid without paying | Critical |
| The client can send a negative or tiny quantity | High if the total is charged or shipped without review; otherwise Medium |
| Checkout fails for every user | Critical |
| Login, signup, or payment code is missing from the files given | Critical if the copy is complete; ask, and state `Confirmed` in the files given |
| Contact form reports success but delivers nothing | High |
| Search fails for words containing `İ` | Medium |
| Missing meta description on secondary pages | Low |
| Missing `Referrer-Policy` with no sensitive URLs | Informational |

Severity is not confidence. Keep both fields. A suspected issue with high potential impact remains `suspected` until verified; explain how to confirm safely.

## 2. Confidence

- **High:** a reproducible test or clear runtime evidence; or source that settles the question alone, with every layer that could change the outcome read and ruled out.
- **Medium:** strong evidence in code or configuration, but a layer you could not see (live database, proxy, environment value, missing file) could change the outcome.
- **Low:** heuristic, incomplete context, scanner hint, or unverified assumption.

## 3. Evidence status

- **Confirmed:** the defect was observed at runtime, or is plainly present in the code that was read. Name the method, so that nobody mistakes code inspection for a test.
- **Suspected:** plausible, but it depends on something not seen.
- **Not verified:** cannot conclude due to missing environment, permissions, tools, or data.

Examples for source-only work:

| Situation | Status | Confidence |
|---|---|---|
| Handler, router, and middleware were all read, and none checks ownership | Confirmed | High |
| A migration grants access without RLS; the live database was not seen | Confirmed in the migration | Medium |
| A pasted snippet has no ownership check; the middleware was not shown | Suspected | Medium |
| A link differs from the file name only in letter case; the host is unknown | Confirmed mismatch | Medium for the 404 |

## 4. Scoring method

Scores are optional and must not create false precision. If a numeric score is requested, score each domain only when enough checks were actually executed.

Suggested domain weights for an overall technical quality score:
- Security and privacy implementation: 25%
- Core functionality and data integrity: 25%
- Reliability and test coverage: 15%
- Performance: 10%
- Accessibility: 10%
- SEO/crawlability: 5%
- Responsive technical behavior and browser compatibility: 5%
- Maintainability and deployment operations: 5%

For each domain, define applicable checks and calculate `passed / (passed + failed)`; exclude `NOT TESTED`, `BLOCKED`, and `N/A` from the denominator, but always report their counts. This is a test pass ratio, not a measure of all possible quality. If fewer than half of applicable checks were executed, mark the score `INSUFFICIENT EVIDENCE` rather than inventing a number. Do not compare scores across projects with different check inventories as if they were equivalent.

Leave out domains that are `N/A` or `INSUFFICIENT EVIDENCE`, and rescale the remaining weights to 100%. If Security or Core functionality is `INSUFFICIENT EVIDENCE`, do not give an overall score.

If weighted scoring is used, show the weights and evidence coverage. A high score never overrides a critical/high release blocker.

## 5. Release gates

Check the gates in this order; the first that matches decides.

### NO-GO

Any of the following is sufficient:
- unresolved critical issue;
- known exploitable high-severity access-control or sensitive-data defect;
- data corruption/loss risk in core workflows;
- essential user journey cannot complete;
- a live secret is exposed and not yet rotated;
- production configuration exposes secrets or debug/admin surfaces;
- required backup/restore or migration safety is absent for a high-risk release.

### INSUFFICIENT EVIDENCE

Use when release-critical workflows could not be examined at all, for example with a URL only. State what access would allow a decision.

### CONDITIONAL GO

Use when there is no known critical blocker, but one or more high risks remain, high-impact areas are untested, or external dependencies/approvals are outstanding. List conditions and owner decisions.

### GO WITH RECORDED RISKS

Use only when the defined release-critical checks passed in the tested scope, no known critical/high blocker remains, and residual risks are explicitly documented and accepted by the responsible owner. State untested areas and environment limits.

## 6. Risk acceptance

The auditor may recommend risk acceptance but must not accept risk on behalf of the owner. Record the person/team making the decision, risk, rationale, expiration/review date, and compensating controls when provided.
