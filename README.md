# Tala Thrive, marketing site

Static marketing site for [Tala Thrive](https://talathrive.com), built to be hosted
free on GitHub Pages. Plain HTML, CSS and vanilla JavaScript. **No build step, no
dependencies, no framework.** What is in the repository is exactly what is served.

Ported from the Claude Design prototypes kept in [`design-source/`](design-source/).

---

## Pages

Every page is a directory with an `index.html`, so URLs end in a slash and
carry no `.html`.

| File | URL | What it is |
|---|---|---|
| `index.html` | `/` | Homepage |
| `about/index.html` | `/about/` | About Us, with the story video |
| `practitioners/index.html` | `/practitioners/` | Therapist and coach recruitment |
| `for-businesses/index.html` | `/for-businesses/` | Employer / B2B page with demo form |
| `partner-with-us/index.html` | `/partner-with-us/` | Partnership enquiry |
| `stories/index.html` | `/stories/` | Blog index |
| `stories/<slug>/index.html` | `/stories/<slug>/` | One directory per story (36 today) |
| `story-generational-trauma/index.html` | `/story-generational-trauma/` | Article template, kept as the reference build |
| `shop/index.html` | `/shop/` | Product landing, links out to the Shopify store |
| `privacy-policy/index.html` | `/privacy-policy/` | Privacy Policy |
| `terms/index.html` | `/terms/` | Terms &amp; Conditions |
| `terms-conditions/index.html` | `/terms-conditions/` | Redirect stub to `/terms/` for the URL baked into shipped mobile builds |
| `accessibility/index.html` | `/accessibility/` | Accessibility statement |
| `404.html` | any unknown path | Not-found page, and the deep-link bridge to `app.talathrive.com` |

---

## Running it locally

Any static server will do. There is nothing to install or compile.

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

Opening the files directly with `file://` mostly works, but the fonts and a few
relative paths behave better over HTTP.

---

## Checks

`.github/workflows/ci.yml` runs `scripts/check_site.py` on every pull request and
on `main`. It is not a build; it only verifies the files are consistent. Run it
locally before pushing:

```bash
python3 scripts/check_site.py
```

It fails when a relative `href`/`src` (or a CSS `url()`) points at a file that does
not exist, when an indexable page is missing from `sitemap.xml` or its canonical
URL does not match its path, when a page's site header or footer differs from
`index.html`, when start and end tags do not balance, or when `LINKS.md` is stale.
Redirect stubs marked `noindex` are exempt from the sitemap and header/footer
checks.

---

## Deploying to GitHub Pages

1. Push to `main`.
2. **Settings → Pages → Build and deployment**: source `Deploy from a branch`,
   branch `main`, folder `/ (root)`.
3. The site publishes at the project URL, `https://gshah810.github.io/TalaThrive-marketing-site/`,
   which stays the preview URL until DNS moves. The live site is `https://talathrive.com/`.

`.nojekyll` is committed so GitHub serves the files as-is rather than running them
through Jekyll.

### Custom domain

The custom domain is the apex, `talathrive.com`; `www` redirects to it. Point DNS
at GitHub Pages first (`A`/`AAAA` records for the apex, a `CNAME` for `www` at
`gshah810.github.io`), and only then add a file named `CNAME` at the repository
root containing just `talathrive.com` and tick **Enforce HTTPS** in Settings →
Pages. Certificates are issued automatically and free. Do not commit `CNAME`
before DNS points here: GitHub would start redirecting the working project URL to
a host that does not serve this site yet.

Changing the canonical host is never only a change here: the CRM's allowed
origins and the Turnstile widget's allowed hostnames both name it too, and both
have to be updated in the same piece of work or the two lead forms stop
accepting anything. See **What GitHub Pages cannot do** below.

Every internal link and asset path in this repository is **relative**, so the site
works unchanged at the project-page URL and at the custom domain. The absolute
URLs in `sitemap.xml`, `robots.txt`, the `<link rel="canonical">` / `og:` tags in
each page's `<head>`, and `OWN_PREFIX` in `scripts/gen_links.py` all name
`https://talathrive.com/`. `404.html` detects a `github.io` host at runtime, so
the project URL keeps working for previews without any of those changing.

---

## Structure

```
├── index.html                        homepage
├── about/, practitioners/, …         one directory per page, each an index.html
├── stories/<slug>/                   one directory per story
├── 404.html                          served on any unknown path
├── assets/
│   ├── css/site.css                  all styling, tokens at the top
│   ├── js/site.js                    all behaviour, config block at the top
│   ├── fonts/                        Athletics 400 + 700
│   └── img/                          every image the site owns
├── design-source/                    original prototypes, reference only
├── .nojekyll, robots.txt, sitemap.xml
```

Header and footer markup is duplicated in each page rather than injected by
JavaScript, so the pages render and index correctly without JS. If you change the
navigation, change it in every page (or in `index.html` and re-run the generator
described in the commit history).

---

## Editing content

**Copy and structure** live directly in the HTML. Nothing is templated.

**Colour, type and spacing** are CSS custom properties at the top of
`assets/css/site.css`, taken from the Tala Thrive Design System tokens:

```css
--orange: #E96F0C;   --orange-dark: #BD5B00;   --peach: #FFB36C;
--cream:  #F6EBD8;   --ink: #3B2007;           --brown: #522F14;
```

**Outbound links** (app signup, the Shopify store, the Airtable practitioner
forms, the app stores, socials) are catalogued in [`LINKS.md`](LINKS.md) with the
file and line of every occurrence, so swapping a destination is one find-and-replace.

### The hidden "What we offer" section

The homepage carries a "What We Offer" tabbed section that the design deliberately
kept switched off. It is still in `index.html`, marked with a `hidden` attribute.
Delete that one attribute on `<section class="section section--white" id="services" hidden>`
to bring it back; the tabs are already wired.

---

## What GitHub Pages cannot do

Worth knowing before you plan around it.

**No server, so the page can hold no secret.** The two forms (the For Businesses
demo request and the Partner With Us enquiry) POST JSON straight to the CRM's
public endpoint from the browser. That endpoint authenticates nobody — anything
shipped to a static page is readable by anyone — so instead of a credential, a
submission carries a [Cloudflare Turnstile](https://www.cloudflare.com/products/turnstile/)
token that the CRM verifies server-side. Three things follow:

- **`Content-Type` is the entire header list.** The endpoint's CORS preflight
  permits no other, so an `Authorization` or `apikey` header means the POST never
  leaves the browser. That rules out the `supabase-js` client, which attaches both;
  the code uses a bare `fetch`.
- **The response tells you nothing but "accepted".** Every accepted submission
  returns `{"ok": true}`. Whether it becomes a lead, is routed to B2C follow-up, or
  matches a suppression list is decided later, server-side. The success block is the
  visitor's only feedback, and no confirmation email follows, so success copy says
  "we'll be in touch", never "check your inbox".
- **Turnstile sets no cookies**, which keeps the forms out of UK GDPR / AU Privacy
  Act consent-banner scope.

The Turnstile **site key** sits at the top of `assets/js/site.js`, and is public by
design — it ships in the page source either way, so committing it is safe:

```js
var TURNSTILE_SITE_KEY = '0x4AAAAAAEOu0dVR7X_r08Pf';
```

The matching **secret key** goes in the CRM (Settings → Integrations → Cloudflare
Turnstile secret) and must never appear in this repository. The two are checked as
a pair, and the endpoint fails closed: with no secret set, every submission returns
`403 verification failed`. If you see a blanket 403, check that first — it is far
and away the likeliest cause.

Emptying the site key sends both forms back to composing a pre-filled email in the
visitor's own mail client — nothing is silently swallowed, and the console says
which form fell back and why. That is the switch to reach for if Turnstile ever
needs to come out in a hurry. Any form configured with `mode: 'mailto'` (or no
`endpoint`) keeps that behaviour permanently.

The widget's allowed hostnames are set on the Cloudflare side, and must list
`talathrive.com` first — that is the canonical host, and the only one a real
visitor is ever on. `www.talathrive.com` stays listed as rollback protection,
and `gshah810.github.io` for branch previews. The CRM pins the same three
origins for CORS, and the two lists have to agree.

**Testing.** `http://localhost` is deliberately not an allowed origin — the CORS
allowlist is short and pinned server-side to `https://talathrive.com`,
`https://www.talathrive.com` and `https://gshah810.github.io`. Moving the
canonical host means updating that allowlist and Turnstile's in the same change,
not afterwards. Test from a branch deploy of the real Pages origin; the origin is what
matters, not the path. To check payload shape alone, curl the endpoint with an
`Origin` header set by hand — a `403 verification failed` there is the *pass*
signal, since it means the endpoint, CORS and your JSON were all fine and only the
fake token failed. A `400` means the payload is wrong. Cloudflare also publishes
always-passing test keys; pair the test site key here with the test secret in the
CRM while building, as verification needs both halves of the same pair.

**The canonical host lives in two systems outside this repository.** It is in
the CRM's allowed origins on the `website-form-public` function, and in the
Turnstile widget's allowed hostnames on the Cloudflare side. Move the canonical
host and all three have to move together, in the same piece of work — nothing
here can see either list, so nothing here can catch a stale one. `check_site.py`
passes, every page loads and looks perfectly healthy, and the only symptom is
that both lead forms fail for every visitor, the CRM answering `origin not
allowed`. That is what happened between 8 and 20 September 2026, for twelve
days.

**Rate limit: 5 submissions per hour per IP.** A real person filling in both forms
is nowhere near it; an automatic retry loop is not, which is why a failed submit
never retries on its own.

**`company_size` values are load-bearing.** The four `<select>` values on the
For Businesses form (`1-50`, `51-200`, `201-1000`, `1000+`, with a plain ASCII
hyphen) are promoted onto the CRM's organisation record, whose column accepts
only those exact strings. Anything else is kept on the enquiry but silently not
promoted. Changing those options means telling the CRM side first.

**No payments.** Shop CTAs link out to `shop.talathrive.com`. When the Stripe
workflow is ready, repoint the two product buttons in `shop/index.html`.

**No authentication.** Log in / Sign Up link to `https://app.talathrive.com/login`.

**No redirects, rewrites, or custom headers.** GitHub Pages serves files and
nothing else, so there is no way to set a Content-Security-Policy, add security
headers, or configure server-side redirects. `404.html` is the one hook available.
If you later need any of that, Cloudflare Pages or Netlify are drop-in replacements
for this repository, also free, and would need no code changes.

Two things lean on that one hook, both client-side JavaScript because that is all
a static host allows:

- **The app deep-link bridge in `404.html`.** Once `talathrive.com` and `www`
  serve this site, every already-sent email, calendar entry and password-reset
  link pointing at an old app path lands on `404.html`. The inline script at the
  top of that file forwards any unmatched path to `https://app.talathrive.com`,
  keeping path, query string and hash, unless the path's first segment is one of
  this site's own sections (the `MARKETING` list in the script), in which case the
  visitor sees the normal not-found page. Add a new top-level directory to that
  list when you create one. The same script injects a `<base>` so the page's
  relative assets resolve from the site root however deep the missing URL is.
- **`terms-conditions/index.html`** is a redirect stub to `/terms/`. Shipped mobile
  builds hardcode `www.talathrive.com/terms-conditions` as their Terms link and
  cannot be updated remotely, so the path must keep resolving. Do not delete it.

**The repository is public**, so everything in it is readable by anyone, including
the font files (see below). That is fine for a marketing site, but do not commit
API keys, draft pricing, or internal documents here.

**Usage limits** are soft and generous: 1 GB repository, 100 GB bandwidth a month,
10 builds an hour. This site is about 11 MB in total, about 7 MB of it the Stories
cover images in `assets/img/stories/`, so none of them will bind.

---

## Two things to check before going live

**1. Font licensing.** Athletics is a proprietary typeface. `assets/fonts/` ships
`Athletics.woff` (400) and `Athletics-Bold.ttf` (700), which on a public repository
means redistributing them. Confirm your licence permits web embedding and public
hosting. If it does not, delete the two `@font-face` blocks at the top of
`assets/css/site.css` and the site falls back to the system UI stack; the design
system names **Outfit** as the approved substitute if you would rather self-host
that instead.

**2. External images.** Product photography still hotlinks to
`shop.talathrive.com`. It loads fine, but it is outside this repository.
Everything else, the logo, the hero portrait, the three practitioner photographs,
the app screenshots, the press logos, the onboarding illustrations, every Stories
cover image (`assets/img/stories/`) and the Unsplash stock photography on the
homepage and `/practitioners/`, is stored locally in `assets/img/`, sized for the
page. Story images are capped at 1600 px wide, enough for the 820 px article hero
on a high-density screen and for social previews.
Nothing on this site loads from Framer's CDN or Unsplash's image CDN any more,
so a visitor's browser never contacts either. Keep it that way: save a new stock
photo into `assets/img/` rather than hotlinking it.

---

## Accessibility and performance notes

Carried over from the design work and verified in this build:

- `prefers-reduced-motion` disables the press ticker, the step reveal, the floating
  phones and the sticky CTA transition.
- Every accordion is a real `<button>` with `aria-expanded`; answers expand with a
  `0fr → 1fr` grid transition so long answers are never clipped.
- The star rating carries `role="img"` with a text alternative; decorative SVGs are
  `aria-hidden`.
- Muted text uses `#6B6B70`, which clears WCAG AA on both white and cream.
- No horizontal scroll at any width from 320 px to 1920 px, on any page.
- The About Us video is a click-to-load facade, so YouTube's player and cookies
  only arrive if someone presses play.
- Page weight, counting only this site's own files once the page has been scrolled
  to the end (measured December 2026): about 0.75 MB for the homepage on a standard
  screen and 0.95 MB on a high-density one, 0.55 MB for `/practitioners/` and 0.3 MB
  for `/about/`. `/stories/` is the heaviest at about 4.7 MB once
  every card has loaded, as it shows all 35 cover images. When adding a story,
  shrink its cover to at most 1600 px wide before committing it, and never rename
  an existing cover: the platform scrapes the filename from the card markup for
  the mobile app (see `CLAUDE.md`).
