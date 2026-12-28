# Privacy, Consent, and Turkey-Specific Checks

These are technical checks and prompts for legal review, not legal advice. Laws and thresholds change: confirm current text on official sources before citing a duty, deadline, or amount. Never report "KVKK uyumlu" or "legally compliant"; report what was observed and what needs a lawyer.

## 1. Data map

For each form, cookie, SDK, and log, record: which data, why, where it is stored, who receives it, which country, how long, and how it is deleted. Flag data collected with no visible use. Special-category data (health, biometrics, religion, and similar) and children's data always need qualified review.

## 2. Consent behavior: test, do not assume

- With storage cleared, load the site and list cookies, storage, and third-party requests **before** any choice. Optional analytics and advertising should not run yet where prior consent is required.
- Reject: confirm that nothing optional loads, also after a refresh and on other pages.
- Accept, then withdraw: withdrawal is as easy to find as acceptance, and it takes effect.
- Optional boxes are not pre-ticked. Refusing is not visually hidden or made harder.
- Embeds (video, maps, chat, fonts) are included in the review.
- Consent records store the time, version, and choice.

## 3. User rights in the product

- Account deletion removes or anonymizes data in the database, storage, and third parties, and states what is retained and why.
- Export and correction paths exist where applicable, and verify the requester's identity.
- Backups and logs have a retention limit.

## 4. Turkey: when the business or its audience is in Turkey

Check presence and technical behavior, then flag the content for legal review.

- **KVKK (Law No. 6698), texts and boxes:** an aydınlatma metni is reachable wherever data is collected, before collection. The Board's principle decision 2026/347 (18 February 2026, announced 24 March 2026) makes these points checkable:
  - Aydınlatma and açık rıza are separate texts under separate headings, each with its own statement, even on the same page. One "okudum, kabul ediyorum" box for both is a defect.
  - The aydınlatma box only confirms reading ("okudum, bilgi edindim"). It does not ask for approval or consent.
  - If processing relies on another legal ground, such as a contract, no açık rıza is requested at all.
  - The text is the site's own. Look for another company's name, purposes the site does not have, or a transfer abroad that does not happen.
  - It is short and plain, and states the data categories, purposes, and legal grounds clearly.
- **KVKK, other:** look for the data controller's identity and an application channel. Compare the text with the services actually called (foreign hosting, analytics, email, AI). The rules on transfers abroad changed in 2024: consent is no longer a general basis for regular transfers, and standard contracts have to be notified to the Authority within a short deadline. Flag this and VERBİS registration for review.
- **Commercial messages (Law No. 6563, İYS):** marketing SMS, email, and calls have separate opt-in that is not bundled with membership terms, a working opt-out, and a process for İYS records.
- **E-commerce:** company identity and contact details, ETBİS where applicable, ön bilgilendirme formu and mesafeli satış sözleşmesi shown and accepted **before** payment, a clear payment-obligation button, total price with taxes and delivery, cancellation and withdrawal (cayma) information, and a return process.
- **Outdated sales texts:** the Distance Contracts Regulation changed on 1 January 2026 (Resmî Gazete 24 May 2025, No. 32909). Look for old wording: the customer pays return shipping although the seller names a carrier; phones, tablets, computers, or smartwatches are excluded from withdrawal; or the form does not mention mediation before the consumer court. Flag each for review.
- **Accessibility:** Presidential Circular 2025/10 (Resmî Gazete 21 June 2025, No. 32933) asks listed organizations to meet the Ministry's level A checklist and WCAG 2.2. The list includes public bodies, banks, private hospitals and schools, and passenger transport with a one-year period, and e-commerce service providers with two years. The text names no penalty. If the site belongs to such a sector, report level A failures separately and let the owner confirm scope and dates.
- **Regulated products and claims:** health services, medical devices, medicines, supplements, finance, and similar have their own promotion and sales rules. Flag for specialist review; do not decide. For clinics, dentists, and doctors, the current text is the regulation on promotion and information in health services of 12 November 2025 (Resmî Gazete 33075), which replaced the one of 29 July 2023; checked in December 2026. Facts to collect from such a site: whether it shows the date of the last update and a contact for the site editor (required), and whether it shows prices, discounts, campaigns, patient thank-you messages, or before/after images (forbidden or restricted). Report them as `Suspected`, with the article, for a lawyer to judge.

## 5. Turkish language and locale behavior

These cause real functional bugs and are easy to test.

- **İ/ı casing:** `"I".toLowerCase()` gives `i`, not `ı`, and `"İ".toLowerCase()` gives two code points. Test search, filters, slugs, usernames, and email comparison with `İstanbul`, `ISPARTA`, `ığdır`. Use locale-aware casing for displayed Turkish text and locale-independent casing for identifiers and emails.
- CSS `text-transform: uppercase` needs the correct `lang="tr"` to produce `İ`.
- Sorting uses Turkish order (`localeCompare` with `tr`, or a suitable database collation).
- Slugs map ç, ğ, ı, ö, ş, ü predictably and without collisions.
- Fonts, PDFs, CSV files opened in Excel, SMS, and email subjects show Turkish characters correctly.
- Money and numbers: `1.234,56 ₺` is displayed and parsed correctly; `1.234` is read as one thousand two hundred thirty-four, not as a decimal.
- Phone fields accept `05xx`, `5xx`, and `+90 5xx` forms and store one format. Names accept Turkish letters, spaces, and single-letter parts.
- If a T.C. kimlik no is collected, question whether it is needed, and check storage, masking, and logs.
- Times are stored in UTC and shown in `Europe/Istanbul` where intended.

## 6. Official sources

- KVKK decisions and guides: https://www.kvkk.gov.tr/
- Current legislation text: https://www.mevzuat.gov.tr/ and https://www.resmigazete.gov.tr/
- Accessibility checklist: https://www.aile.gov.tr/
- İYS: https://iys.org.tr/ · ETBİS: https://www.eticaret.gov.tr/
