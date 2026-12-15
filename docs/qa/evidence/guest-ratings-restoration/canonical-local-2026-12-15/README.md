# Original homepage and shared stay cards restored

Classification: RESTORATION / DEFECT CORRECTION, not a new product feature.
Feature IDs: `public.stays.guest_ratings`, `public.home.stay_comparison`,
`public.home.featured_stay`, `public.home.load`.

## Actual environment and identity

- Actual canonical local: http://127.0.0.1:8000/ and https://local.mladis.com/.
- Current development source: `707329021c7264865d0b3534a5ce27cd3325c2b6`.
- Shared-card application: `18fd9e708312a0885829cb2ff13aea94167c9c6a`.
- Original-layout restoration: `cb156dd6299a55c9045e07284c1823814f661600`.
- Original source reference: `3f15dc44c1379b40d3c0e807006d8fecf246f1ad`.
- Accepted rotating aggregate restoration `d851cfb` is preserved in ancestry.
- Production was not contacted or changed. This is not a production release.
- The existing formal release marker remains `release/2026.12.12-3`;
  it does not identify the active development source. No release tag created.

Piter approved restoration after viewing the old application screenshots.
Viber is informed; Piter remains the visual approval authority.

## Restored and corrected

The original hero-card structure, four information cards, rotating ratings,
three equal stay cards, trust/map split, booking spotlight and nearby-area
layout are restored. Booking and agent context/authorization remain intact.

One `PublicStay` model owns each property's identity and rating validity.
One `StayCard` renders the existing hero, listing and map presentations.
Home and About consume the same listing-card component. One `StayGuestRating`
renders listing badges, hero stars, map ratings, details and rotating widgets.
There are no duplicated booking objects or per-page rating sources.

Property names come from `BookableItem.name`; deposit policy comes from
existing pricing settings. Inquiry creation remains payment-free, with
reviewed-quote wording rather than the obsolete automatic payment hold.

Stored public snapshots: G-101 4.93/42, G-102 4.88/24 and combined 4.69/26.
These are existing listing-specific records, not a new Airbnb scrape.
No invented testimonials, stock guest portraits, pooled scores or unapproved
private guest highlights were restored. Historical code was compared using
copied current public data, not a recovered historical database; those
screenshots establish the old layout, not historical rating values.

## Executed verification

| Check | Result |
| --- | --- |
| Full Django bookings suite | 343 passed |
| Shared model identity and honest missing rating | 2 passed |
| Ratings browser regression | 30 passed: EN/ES, 1440/834/390, detail routes, timing, controls, reduced motion, missing data |
| Actual canonical home and About | 3 viewport cases passed, 3 shared listing cards on each route |
| Actual five-second rotation | Both widgets: G-101 -> G-102 -> combined -> G-101; pause/next/previous passed |
| Django check | Passed |
| Migration drift | None |
| `npm run build:django` | Passed; generated JS/CSS committed |
| Served bundle hashes | Exact match to local committed artifacts |
| Browser page errors / broken images / horizontal overflow | None in executed public checks |
| Source-only peer review | No concrete bugs found in shared-card delta; no independent runtime claim |

The final About test initially had a syntax error; only the test assertion
was corrected, then all three viewport cases passed. Earlier isolated full
suite attempts had fixture-only middleware, static manifest and Microsoft
environment inconsistencies. After test-only isolation, 343 passed; auth
application source and canonical `.env` were not changed to force a pass.

Browser tests used DNT, declined consent and no application POST requests.
No real inquiry, agent/provider call, payment or customer email was executed.
Official Maps read-only RPCs were allowed for actual tiles. The embedded
place-info panel sometimes reports 'Place info could not load' in headless
anonymous browsing; tiles, stay overlays, links and layout were verified,
but full third-party place-info availability is not claimed.

Existing build warnings for `stay-6br.jpg` and bundle size remain; actual
property images loaded in these browser checks. No unrelated dependency work.

## Actual canonical-local visuals

### Hero and metrics
![Actual desktop hero and ratings strip](canonical-local-1440-header.jpg)

### Shared property cards with rating badges
![Actual three property cards](canonical-local-1440-stays.jpg)

### Trust and map
![Actual trust and map split](canonical-local-1440-trust.jpg)

### Booking spotlight and unchanged inquiry path
![Actual booking section](canonical-local-1440-booking.jpg)

### Nearby-area section
![Actual nearby-area section](canonical-local-1440-area.jpg)

### About uses the same cards
![Actual About page](canonical-local-1440-about.jpg)

### Tablet and mobile
![Actual 834px homepage](canonical-local-834-full.jpg)
![Actual 390px homepage](canonical-local-390-full.jpg)

### Actual timed rotation
![G-101, G-102, combined and wraparound, about 5.3 seconds per frame](canonical-local-rotation.gif)

See the JSON records for exact capture timestamps, route, application and
asset hashes. These are actual canonical-local screenshots, not a widget
mock or production deployment proof.

## Preservation and cleanup

Existing owner edits, staged deletions, owner-only source modes, configuration,
database and private runtime state were preserved. Owner-diff fingerprint:
`e42a7c2865f51dc1201a030671638882d252d45b9e18555190098cbd57b18580`.
The verified private rollback backup remains intentionally retained.
The canonical launcher, loopback Gunicorn and existing named tunnel remain
running for review. Old comparison ports 8001/8002 are closed.

No claims of full-site operational completion or current transactional
production acceptance follow from this bounded public-view restoration.
