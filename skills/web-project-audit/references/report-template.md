# Web Project Technical Audit Report

> Replace placeholders. Do not leave implied success where no test was run.
> Translate headings into the user's language and drop sections that do not apply.
> For a focused audit, use sections 1, 5, 9, and 10 only. For a small project or an owner who is not a developer, use the compact form below.
> Keep the field names, the `[F-001]` headings, and the severity line in this form, so that `report_check.py` can read them.

Turkish headings: Yönetici özeti · Proje profili · Test özeti · Çalıştırılan komutlar · Bulgular · Yayını engelleyenler · Düzeltmeler ve regresyon · Puanlar · Test edilmeyen alanlar · Öncelikli eylem planı · Nihai karar ve sınırlar

Turkish summary labels: Önem derecesine göre bulgular · Genel karar

Turkish finding fields: Kategori · Önem · Güven · Durum · Konum · Kanıt · Yeniden üretme · Beklenen · Gözlenen · Etki · Öneri · Uygulanan düzeltme · Düzeltme sonrası doğrulama

## Compact form

In this order:

1. The decision and its reason in two or three plain sentences, then the severity line and the decision line from section 1.
2. What was read, what was run, and that nothing was changed. State the method here once; name it in a finding only where it differs.
3. Findings by severity. Each needs only severity, confidence, status, location, evidence, impact, recommendation, and how to verify the fix. Group Low items into one or two findings.
4. What is in good order, only where evidence supports it.
5. What was not tested, and what is needed.
6. The next steps in order, starting with what to do today.

Leave out the profile, test-count, command, and score tables. Explain a vocabulary term once, where it first appears.

## 1. Executive summary

- **Project:** [name]
- **Audit date:** [YYYY-MM-DD]
- **Mode:** [Audit / Audit and fix / Focused audit / Release readiness / Re-audit]
- **Environment:** [local / staging / production / unknown]
- **Audited scope:** [routes, roles, workflows, APIs, components]
- **Excluded scope:** [items]
- **Access:** [source + running app / source only / URL only / snippets]
- **Version audited:** [commit, branch, or deployment date]
- **Findings by severity:** [Critical n / High n / Medium n / Low n / Informational n]
- **Overall decision:** [NO-GO / CONDITIONAL GO / GO WITH RECORDED RISKS / INSUFFICIENT EVIDENCE; omit for a focused audit]
- **Main conclusion:** [2–5 sentences]

## 2. Project profile

| Item | Observed value | Evidence/source |
|---|---|---|
| Frontend | | |
| Backend | | |
| Runtime | | |
| Package manager | | |
| Database | | |
| Authentication | | |
| Hosting/deployment | | |
| Test framework | | |
| CI | | |

Do not include secret values.

## 3. Test summary

| Domain | PASS | FAIL | NOT TESTED | BLOCKED | N/A | Evidence/notes |
|---|---:|---:|---:|---:|---:|---|
| Core functionality | | | | | | |
| Responsive behavior | | | | | | |
| API/backend | | | | | | |
| Database/data integrity | | | | | | |
| Security | | | | | | |
| Performance | | | | | | |
| SEO | | | | | | |
| Accessibility | | | | | | |
| Browser compatibility | | | | | | |
| Code quality/build | | | | | | |
| Privacy/consent | | | | | | |
| Email/integrations | | | | | | |
| Deployment/operations | | | | | | |

Name each counted check in the notes column. A count that nobody can trace is worth nothing.

## 4. Commands executed

| Command | Working directory | Exit status | Result | Notes |
|---|---|---:|---|---|
| | | | | |

Only list commands actually executed. Redact sensitive output.

## 5. Findings

Repeat this block for each issue:

### [F-001] [Short finding title]

- **Category:** [security/functionality/performance/etc.]
- **Severity:** [Critical/High/Medium/Low/Informational]
- **Confidence:** [High/Medium/Low]
- **Status:** [Confirmed/Suspected/Not verified]
- **Location:** [file:line, route, endpoint, component, or config]
- **Method:** [runtime / automated tool / code inspection / user-reported]
- **Evidence:** [test output, observed behavior, code path]
- **Reproduction:** [safe, concise steps]
- **Expected:** [expected behavior]
- **Observed:** [actual behavior]
- **Impact:** [user/business/security impact]
- **Recommendation:** [specific remediation, with a short code example when useful]
- **Effort:** [small / medium / large]
- **How to verify the fix:** [one safe step that fails now and passes after the fix]
- **Fix applied:** [none or exact change]
- **Post-fix verification:** [test and result, or not tested]

### Worked example

### [F-001] Başka kullanıcının siparişi okunabiliyor

- **Kategori:** Güvenlik / yetkilendirme
- **Önem:** High · **Güven:** High · **Durum:** Confirmed
- **Konum:** `app/api/orders/[id]/route.ts:14`, `GET /api/orders/:id`
- **Yöntem:** runtime (yerel ortam, iki test kullanıcısı)
- **Kanıt:** B kullanıcısının oturumu, A kullanıcısının siparişi için `200` aldı. Sorgu yalnızca `id` ile filtreliyor.
- **Beklenen / Gözlenen:** `404` veya `403` / `200` ve sipariş içeriği
- **Etki:** Giriş yapan herkes başkalarının ad, adres ve sipariş bilgisini görebilir.
- **Öneri:** Sorguya `userId: session.user.id` koşulunu ekle; iki kullanıcılı bir negatif test yaz.
- **Efor:** small
- **Nasıl doğrulanır:** B kullanıcısıyla aynı istek `404` dönmeli.
- **Uygulanan düzeltme:** yok (salt denetim)

The example is an illustration, in Turkish to show translated field names. Never copy its content into a real report.

## 6. Release blockers

| ID | Blocker | Why it blocks release | Required action | Owner/status |
|---|---|---|---|---|
| | | | | |

## 7. Fixes and regression results

| Finding ID | Files changed | Fix summary | Focused test | Regression/build result |
|---|---|---|---|---|
| | | | | |

Include a summary of the reviewed diff and any unrelated pre-existing changes preserved.

## 8. Scores (only with sufficient evidence)

| Domain | Score or status | Executed checks / applicable checks | Notes |
|---|---:|---:|---|
| Security | | | |
| Functionality/data integrity | | | |
| Reliability/testing | | | |
| Performance | | | |
| Accessibility | | | |
| SEO | | | |
| Responsive/browser compatibility | | | |
| Maintainability/operations | | | |
| **Overall** | | | |

If evidence is insufficient, write `INSUFFICIENT EVIDENCE`; do not guess.

## 9. Untested, blocked, and out-of-scope areas

| Area | Status | Why not tested | What is needed to verify |
|---|---|---|---|
| | | | |

## 10. Prioritized action plan

1. **Immediate / release blocker:** [action]
2. **Before release:** [action]
3. **Next iteration:** [action]
4. **Longer-term hardening:** [action]

## 11. Final decision and limitations

State the decision, tested environment, exact coverage, unresolved risks, and what the report does not prove. Do not claim that the application is completely secure, legally compliant, scalable, or bug-free.
