# Performance, SEO, and Accessibility Audit Guide

## 1. Performance

### Metrics

Where supported, measure Core Web Vitals:
- Largest Contentful Paint (LCP): loading performance.
- Interaction to Next Paint (INP): interaction responsiveness.
- Cumulative Layout Shift (CLS): visual stability metric; investigate unexpected shifts as a functional/experience defect, not an aesthetic critique.

"Good" thresholds, checked against web.dev in December 2026, at the 75th percentile of real page loads, for mobile and desktop separately:

| Metric | Good |
|---|---|
| LCP | 2.5 s or less |
| INP | 200 ms or less |
| CLS | 0.1 or less |

Recheck the linked page if it is reachable, since thresholds can change. INP needs real interaction, so Lighthouse cannot measure it; Total Blocking Time is the lab proxy and must be labeled as such. Do not report the retired FID metric.

Run lab tests at least three times and report the median, on a production build. Development servers are far slower and give misleading numbers. Separate lab data (Lighthouse/controlled browser) from field data (real-user monitoring). Record URL, device profile, network profile, test date, and repeat count.

### Sources of regressions

- oversized/unoptimized images and media;
- render-blocking CSS/JS;
- large JavaScript bundles and unused code;
- excessive third-party scripts;
- repeated API calls and request waterfalls;
- missing/incorrect cache headers;
- slow server responses and database queries;
- long main-thread tasks;
- layout shifts from late content injection;
- memory leaks and unbounded client state.

Common fixes worth checking first: do not lazy-load the LCP image; set width and height on images and embeds; use responsive modern image formats; load only the needed font files and weights; defer third-party scripts; split code by route.

Do not optimize based only on theoretical advice. Measure before and after. Avoid removing required features just to improve a score.

## 2. SEO and crawlability

Check:
- unique and relevant page titles/descriptions;
- a coherent heading hierarchy and semantic page structure;
- canonical URLs and duplicate URL handling;
- index/noindex and robots directives;
- XML sitemap accuracy and reachable canonical URLs;
- internal links and broken links;
- server-rendered or otherwise crawlable primary content where required by the chosen search engine;
- metadata for social sharing;
- structured data validity and policy compliance;
- redirect chains, soft 404s, and status codes;
- internationalization/hreflang only when the site is multilingual;
- pagination and faceted-navigation handling;
- no accidental `noindex` or `Disallow: /` left over from staging, and staging itself not indexed;
- one preferred host and protocol (www or not, HTTPS), with permanent redirects after URL changes;
- local business details that are consistent across the site, where relevant;
- titles, descriptions, and canonical tags present in the initial HTML, not only after JavaScript;
- image alternative text as an accessibility and image-context signal, not keyword stuffing.

Do not promise rankings or indexing. Search engine behavior is external and cannot be guaranteed by code review alone.

Outdated advice to avoid, checked against Google's documentation updates in December 2026:

- FAQ rich results stopped appearing in Google in May 2026, and HowTo ended earlier. Existing markup is harmless; do not recommend adding it to gain a rich result.
- Google Search does not use `llms.txt`. A missing file is not an SEO defect. Other services may read it, so call it optional.
- There is no special markup for Google's AI features. Crawlable text, clear structure, and normal indexing controls are what matter.
- `robots.txt` controls crawling, not indexing, and does not protect private pages. A page blocked there can still be indexed from links, and its `noindex` is never seen.
- Blocking AI crawlers is a business choice. Report the current state; do not decide it.

## 3. Accessibility

Use WCAG 2.2 AA as a target baseline when appropriate, but do not claim formal conformance without a complete audit and applicable evaluation method.

Check:
- semantic HTML and accessible names;
- keyboard access to all interactive controls;
- logical focus order and visible focus;
- dialogs that trap/restore focus appropriately;
- status and error announcements for assistive technology;
- form labels, instructions, required state, and error association;
- accessible authentication flows;
- contrast and non-color-only status cues;
- text resize and browser zoom;
- reduced-motion preferences;
- captions/transcripts for relevant media;
- landmarks and heading hierarchy;
- touch/target behavior and pointer alternatives;
- accessible tables and data visualizations;
- correct page language, and language changes marked;
- a skip link or equivalent, and a page title that updates on client-side navigation.

WCAG 2.2 added criteria that older tools miss. At levels A and AA:
- focused elements are not fully hidden by sticky headers or banners (2.4.11);
- dragging has a single-pointer alternative (2.5.7);
- targets are at least 24×24 CSS px, or meet a listed exception such as spacing (2.5.8);
- help appears in a consistent place (3.2.6);
- information already given is not requested again in the same process (3.3.7);
- login does not depend on a memory or puzzle test without an alternative, and allows paste and password managers (3.3.8).

Contrast at AA: 4.5:1 for normal text, 3:1 for large text, and 3:1 for meaningful interface parts. Measure it; do not judge by eye. Use native HTML elements before adding ARIA, because wrong ARIA is worse than none.

Automated scanners identify only a subset of issues. Combine automation with keyboard checks, screen-reader checks where available, and manual review. Record assistive technology/browser combinations actually tested.

A quick keyboard pass finds what scanners miss: Tab through the page from the address bar, watch that focus is always visible and in order, open and close each menu and dialog with the keyboard, submit the main form with errors, and complete the main task without a mouse.

Accessibility can also be a legal duty. In the EU, the European Accessibility Act has applied to many consumer services since June 2025. For Turkey, see [privacy-and-turkey.md](privacy-and-turkey.md). Report the technical state and leave the legal conclusion to a lawyer.

## 4. Evidence and remediation

For each finding, provide the metric or accessibility criterion, test conditions, specific element/URL, observed result, impact, and fix. Re-measure after changes using the same conditions. Keep field and lab results separate.

Useful official references:
- Web Vitals: https://web.dev/articles/vitals
- PageSpeed Insights: https://pagespeed.web.dev/
- Lighthouse: https://developer.chrome.com/docs/lighthouse/overview/
- Google Search Central: https://developers.google.com/search/docs
- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- WAI-ARIA Authoring Practices: https://www.w3.org/WAI/ARIA/apg/
