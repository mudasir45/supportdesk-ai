# Servio — Product Requirements Document

Nov 2, 2026 · Version 1.0 (Draft)

## 1\. Overview

Servio is a voice-first marketplace that connects local service seekers in Pakistan with nearby service providers (electricians, plumbers, AC technicians, carpenters, mobile and computer repair). It launches as a test in Depalpur and Okara in December 2026.

**One-line pitch:** Find a trusted local karigar by sending a voice note, the way you already use WhatsApp.

**Vision:** Anyone in Pakistan, whether or not they can read or type comfortably, can offer or find a local service in under three minutes, in Urdu or Punjabi.

**How it makes money:** Seekers use Servio for free. Providers buy coins and spend them when a seeker reveals their phone number, or later to boost their profile or get a verified badge. Servio never handles the payment for the job itself, which stays cash between seeker and provider.

**Core principles**

-   **Voice first:** every input that matters can be spoken: profile, job post, bid.

-   **The app does the work:** AI turns speech into structured profiles and jobs; the user only talks, taps and confirms.

-   **Fair to providers:** fixed prices in rupees, refunds for bad leads, capped competition per job.

-   **Built for small towns:** low-end Android phones, expensive data, Urdu by default.

## 2\. Problem and market context

In small towns, people find a karigar through word of mouth, and karigars find work the same way. Existing Pakistani apps target big-city users who are comfortable typing in English; none is built around voice in Urdu and Punjabi.

**Problems we solve**

-   Seekers: no quick way to find an available, rated provider nearby; existing apps need typing and reading.

-   Providers: no way to market themselves beyond personal contacts; most cannot set up an online profile on their own.

### Competitors and their business models

<table style="min-width: 100px;"><colgroup><col><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Platform</p></th><th colspan="1" rowspan="1"><p>Model</p></th><th colspan="1" rowspan="1"><p>How it earns</p></th><th colspan="1" rowspan="1"><p>Weakness we exploit</p></th></tr><tr><td colspan="1" rowspan="1"><p><a target="_blank" rel="noopener noreferrer nofollow" href="https://getlatka.com/companies/mahircompany.com">Mahir Company</a> (Pakistan)</p></td><td colspan="1" rowspan="1"><p>Managed service in big cities</p></td><td colspan="1" rowspan="1"><p>Fixed-price bookings; about 101 staff incl. dispatchers</p></td><td colspan="1" rowspan="1"><p>Heavy operations, big cities only</p></td></tr><tr><td colspan="1" rowspan="1"><p><a target="_blank" rel="noopener noreferrer nofollow" href="https://apps.apple.com/at/app/supertasker-pk/id1534995064?l=en-GB">Supertasker</a> (Pakistan)</p></td><td colspan="1" rowspan="1"><p>Post a task, taskers make offers</p></td><td colspan="1" rowspan="1"><p>Task marketplace</p></td><td colspan="1" rowspan="1"><p>Text-based, not voice-first</p></td></tr><tr><td colspan="1" rowspan="1"><p><a target="_blank" rel="noopener noreferrer nofollow" href="https://app.dealroom.co/companies/fixdar">FixDar</a> (Karachi)</p></td><td colspan="1" rowspan="1"><p>Verified handymen marketplace</p></td><td colspan="1" rowspan="1"><p>Service bookings; CNIC and police checks</p></td><td colspan="1" rowspan="1"><p>Karachi only</p></td></tr><tr><td colspan="1" rowspan="1"><p><a target="_blank" rel="noopener noreferrer nofollow" href="https://startuptalky.com/urban-company-success-story">Urban Company</a> (India)</p></td><td colspan="1" rowspan="1"><p>Commission on each job</p></td><td colspan="1" rowspan="1"><p>About 20%, beauty cut from 30% to 25%</p></td><td colspan="1" rowspan="1"><p>Needs in-app payment; partner protests</p></td></tr><tr><td colspan="1" rowspan="1"><p><a target="_blank" rel="noopener noreferrer nofollow" href="https://thinkinsights.net/digital-transformation/thumbtacks-two-sided-marketplace">Thumbtack</a> (US)</p></td><td colspan="1" rowspan="1"><p>Pay per lead</p></td><td colspan="1" rowspan="1"><p>Pros pay for leads; valued at $3.2B</p></td><td colspan="1" rowspan="1"><p>Pricing can be opaque</p></td></tr><tr><td colspan="1" rowspan="1"><p><a target="_blank" rel="noopener noreferrer nofollow" href="https://thegtmdirectory.com/tools/bark">Bark</a> (UK and others)</p></td><td colspan="1" rowspan="1"><p>Pay per lead (credits)</p></td><td colspan="1" rowspan="1"><p>Credits unlock customer contact; no commission</p></td><td colspan="1" rowspan="1"><p>Fake leads, no refunds, expiring credits</p></td></tr></tbody></table>

**Our position:** the proven Thumbtack/Bark pay-per-lead model, adapted for a cash economy, delivered by voice in Urdu and Punjabi, with fair-lead rules that fix Bark's best-known complaints. Thumbtack tried commissions first and switched to leads because commissions did not work ([source](https://www2.kreezalid.com/thumbtack-business-model)).

**Main competitor in practice:** word of mouth ("the electrician from the bazaar"). Servio must be faster and more trusted than asking a neighbour.

## 3\. Target users and personas

Servio has three user types: providers (who pay), seekers (who are free), and admins (the Servio team).

<table style="min-width: 100px;"><colgroup><col><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Persona</p></th><th colspan="1" rowspan="1"><p>Who</p></th><th colspan="1" rowspan="1"><p>Needs</p></th><th colspan="1" rowspan="1"><p>Constraints</p></th></tr><tr><td colspan="1" rowspan="1"><p><strong>Provider: Rafiq, electrician, Depalpur</strong></p></td><td colspan="1" rowspan="1"><p>Works from a bazaar shop or home; gets work by referral</p></td><td colspan="1" rowspan="1"><p>More customers, a profile that shows his work, predictable lead costs</p></td><td colspan="1" rowspan="1"><p>Speaks Punjabi, reads little Urdu, low-end Android, uses WhatsApp daily, no email</p></td></tr><tr><td colspan="1" rowspan="1"><p><strong>Seeker: Ayesha, housewife, Okara</strong></p></td><td colspan="1" rowspan="1"><p>Needs a fan fixed or an AC serviced</p></td><td colspan="1" rowspan="1"><p>Someone available, nearby and trustworthy, fast</p></td><td colspan="1" rowspan="1"><p>Prefers Urdu, comfortable with WhatsApp voice notes, not with forms</p></td></tr><tr><td colspan="1" rowspan="1"><p><strong>Seeker: Imran, shop owner, Okara</strong></p></td><td colspan="1" rowspan="1"><p>Needs repairs at his shop or home</p></td><td colspan="1" rowspan="1"><p>Quick quotes and a fair price</p></td><td colspan="1" rowspan="1"><p>Busy; wants to post once and get calls</p></td></tr><tr><td colspan="1" rowspan="1"><p><strong>Admin: Servio team</strong></p></td><td colspan="1" rowspan="1"><p>Two founders</p></td><td colspan="1" rowspan="1"><p>Approve coin top-ups, handle refunds and reports, moderate content</p></td><td colspan="1" rowspan="1"><p>Small team, so tools must be simple</p></td></tr></tbody></table>

**Launch geography:** Depalpur and Okara city range only.

**Service categories at launch (hardware services):** electrician, plumber, AC technician, carpenter, painter, geyser/appliance repair, mobile repair, computer/laptop repair, CCTV installation, handyman/general labour. The list is admin-editable.

## 4\. Goals and success metrics

The December test answers one question: **will small-town providers pay coins for leads from Servio?** The targets below are proposed for the first 60 days after launch and should be adjusted after week 2.

<table style="min-width: 75px;"><colgroup><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Metric</p></th><th colspan="1" rowspan="1"><p>Target (60 days)</p></th><th colspan="1" rowspan="1"><p>Why it matters</p></th></tr><tr><td colspan="1" rowspan="1"><p>Providers with a completed profile</p></td><td colspan="1" rowspan="1"><p>150</p></td><td colspan="1" rowspan="1"><p>Enough supply to answer most jobs</p></td></tr><tr><td colspan="1" rowspan="1"><p>Provider onboarding completion rate</p></td><td colspan="1" rowspan="1"><p>70% of those who start</p></td><td colspan="1" rowspan="1"><p>Proves voice onboarding works</p></td></tr><tr><td colspan="1" rowspan="1"><p>Median onboarding time</p></td><td colspan="1" rowspan="1"><p>Under 5 minutes</p></td><td colspan="1" rowspan="1"><p>Core promise of the product</p></td></tr><tr><td colspan="1" rowspan="1"><p>Seekers registered</p></td><td colspan="1" rowspan="1"><p>400</p></td><td colspan="1" rowspan="1"><p>Demand side</p></td></tr><tr><td colspan="1" rowspan="1"><p>Jobs posted</p></td><td colspan="1" rowspan="1"><p>250</p></td><td colspan="1" rowspan="1"><p>Demand activity</p></td></tr><tr><td colspan="1" rowspan="1"><p>Jobs with at least 1 bid within 2 hours</p></td><td colspan="1" rowspan="1"><p>70%</p></td><td colspan="1" rowspan="1"><p>Liquidity</p></td></tr><tr><td colspan="1" rowspan="1"><p>Contact reveals</p></td><td colspan="1" rowspan="1"><p>300</p></td><td colspan="1" rowspan="1"><p>Main revenue event</p></td></tr><tr><td colspan="1" rowspan="1"><p>Providers who buy coins at least once</p></td><td colspan="1" rowspan="1"><p>30</p></td><td colspan="1" rowspan="1"><p>Validates the business model</p></td></tr><tr><td colspan="1" rowspan="1"><p>Lead refund rate</p></td><td colspan="1" rowspan="1"><p>Under 10%</p></td><td colspan="1" rowspan="1"><p>Lead quality</p></td></tr><tr><td colspan="1" rowspan="1"><p>Seekers who rate a provider</p></td><td colspan="1" rowspan="1"><p>30% of reveals</p></td><td colspan="1" rowspan="1"><p>Trust loop</p></td></tr><tr><td colspan="1" rowspan="1"><p>AI extraction accepted without correction</p></td><td colspan="1" rowspan="1"><p>80%</p></td><td colspan="1" rowspan="1"><p>AI quality</p></td></tr></tbody></table>

**Non-goals for v1:** profitability, cities outside Depalpur and Okara, in-app payment for jobs, native mobile apps.

## 5\. Scope

v1 ships the full lead loop (onboard, post, bid, reveal, rate) with manual coin top-up. Everything that does not prove or protect that loop waits.

<table style="min-width: 100px;"><colgroup><col><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Feature</p></th><th colspan="1" rowspan="1"><p>v1 (Dec 2026 test)</p></th><th colspan="1" rowspan="1"><p>v2</p></th><th colspan="1" rowspan="1"><p>Later</p></th></tr><tr><td colspan="1" rowspan="1"><p>Phone OTP login (WhatsApp first, SMS fallback)</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Email login as an option</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Provider voice onboarding with AI-built profile</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Work photo upload</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Seeker job post by text or voice note</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>AI extraction of job details + follow-up questions</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Provider bids by text or voice note, with price</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Contact reveal paid in coins (auto-deduct)</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Direct contact from a provider profile (paid in coins)</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Ratings and reviews after a job</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Fair-lead rules (refunds, max 3 reveals per job)</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Starter coins on signup</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Manual coin top-up via JazzCash/Easypaisa transfer</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Admin panel (Django admin)</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Urdu / English / Roman Urdu interface</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>PWA install + web push (Android)</p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Automatic JazzCash/Easypaisa checkout</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Profile boost</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Verified badge (paid, CNIC check)</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Coin bundles and Servio Pro monthly pack</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>WhatsApp bot for provider onboarding</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>Category-based reveal pricing</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>AI matching and job recommendations</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td></tr><tr><td colspan="1" rowspan="1"><p>Native Android app</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td></tr><tr><td colspan="1" rowspan="1"><p>New cities</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td></tr><tr><td colspan="1" rowspan="1"><p>Local shop advertising</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>Yes</p></td></tr></tbody></table>

## 6\. Key user flows

Five flows make up v1. Each is designed so that a user who cannot type can still finish it.

### 6.1 Provider sign-up and voice onboarding (target: under 5 minutes)

1.  Provider opens a WhatsApp link (shared by an agent, a shop or another provider) that opens the PWA.

2.  Picks a language: Urdu, English or Roman Urdu (Urdu pre-selected). Picks role: "I offer a service".

3.  Enters a phone number (or email) and receives an OTP on WhatsApp; SMS if WhatsApp fails.

4.  Onboarding plays pre-recorded voice questions one by one. For each, the provider holds the mic button and answers in Urdu or Punjabi, like a WhatsApp voice note:

    1.  Your name?

    2.  What work do you do?

    3.  Which areas or towns do you work in?

    4.  How many years of experience?

    5.  What do you usually charge?

    6.  When are you available?

5.  Each answer can also be typed, or skipped and filled later.

6.  AI turns the answers into a profile card: categories, service areas, experience, price range, availability and a short Urdu bio.

7.  The card is shown with icons and read back by voice. Provider taps ✅ to confirm, or 🎤 on any field to re-record it.

8.  Provider adds work photos (camera or gallery; compressed on the phone before upload) and an optional profile photo.

9.  Profile goes live; provider receives starter coins and a short voice tutorial on how leads and coins work.

### 6.2 Seeker sign-up

1.  Seeker opens Servio and picks "I need a service".

2.  Enters name and phone number; verifies with a WhatsApp OTP (protects providers from fake accounts).

3.  Done. No other verification.

### 6.3 Seeker posts a job

1.  Seeker taps a category icon, or taps "Not sure".

2.  Describes the job by voice note or text, and optionally adds photos (e.g. the broken fan).

3.  AI extracts: category, problem, location/area, urgency, preferred time and budget if mentioned.

4.  If something required is missing (area, category), the app asks one short follow-up question by voice and text.

5.  Seeker sees a summary card, confirms, and the job is published to matching providers in that area.

### 6.4 Provider bids

1.  Matching providers get a notification (web push, plus WhatsApp for important events).

2.  Provider listens to the voice note or reads the text and the AI summary.

3.  Provider bids by voice note or text and must include a price. Price types: fixed price, price range, or "visit first, then final price" with a visit charge.

4.  Bidding is free. The bid is screened for phone numbers before it is shown (see section 13).

### 6.5 Contact reveal, direct contact and rating

1.  Seeker reviews bids (listens to voice bids, sees price, rating and photos) and taps "Show number" on a provider.

2.  Coins are deducted from the provider automatically (default 5 coins = PKR 50). Both sides receive each other's number and a WhatsApp/Call button.

3.  If the provider has too few coins, the seeker sees "provider unavailable right now" and the provider is notified to top up; the reveal completes as soon as coins are added.

4.  A seeker can reveal at most 3 providers per job.

5.  Direct contact: a seeker can open any provider's profile and tap "Contact"; this follows the same reveal rule and cost.

6.  If the seeker's number is wrong, switched off or never answers, the provider taps "Report lead" within 48 hours; coins are refunded automatically for the first claims and reviewed by an admin after that.

7.  24 hours after a reveal, the seeker is asked by voice and text: "Did you hire this provider?" and, if yes, to rate (1 to 5 stars) and leave an optional voice or text review.

## 7\. Functional requirements (v1)

Priority: P0 = must ship in December, P1 = ship if time allows.

<table style="min-width: 100px;"><colgroup><col><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>ID</p></th><th colspan="1" rowspan="1"><p>Module</p></th><th colspan="1" rowspan="1"><p>Requirement</p></th><th colspan="1" rowspan="1"><p>Priority</p></th></tr><tr><td colspan="1" rowspan="1"><p>AUTH-1</p></td><td colspan="1" rowspan="1"><p>Auth</p></td><td colspan="1" rowspan="1"><p>Sign up and log in with phone number + OTP via WhatsApp; SMS fallback</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>AUTH-2</p></td><td colspan="1" rowspan="1"><p>Auth</p></td><td colspan="1" rowspan="1"><p>Email + OTP as an alternative</p></td><td colspan="1" rowspan="1"><p>P1</p></td></tr><tr><td colspan="1" rowspan="1"><p>AUTH-3</p></td><td colspan="1" rowspan="1"><p>Auth</p></td><td colspan="1" rowspan="1"><p>Rate-limit OTP requests per number and per device</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>AUTH-4</p></td><td colspan="1" rowspan="1"><p>Auth</p></td><td colspan="1" rowspan="1"><p>One account can switch between provider and seeker roles</p></td><td colspan="1" rowspan="1"><p>P1</p></td></tr><tr><td colspan="1" rowspan="1"><p>PROV-1</p></td><td colspan="1" rowspan="1"><p>Provider</p></td><td colspan="1" rowspan="1"><p>Voice onboarding with pre-recorded questions and hold-to-record answers</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>PROV-2</p></td><td colspan="1" rowspan="1"><p>Provider</p></td><td colspan="1" rowspan="1"><p>AI builds a structured profile; provider confirms or re-records each field</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>PROV-3</p></td><td colspan="1" rowspan="1"><p>Provider</p></td><td colspan="1" rowspan="1"><p>Upload up to 10 work photos, compressed client-side to under 300 KB each</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>PROV-4</p></td><td colspan="1" rowspan="1"><p>Provider</p></td><td colspan="1" rowspan="1"><p>Edit profile by voice or text at any time</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>PROV-5</p></td><td colspan="1" rowspan="1"><p>Provider</p></td><td colspan="1" rowspan="1"><p>Set availability on/off with one tap</p></td><td colspan="1" rowspan="1"><p>P1</p></td></tr><tr><td colspan="1" rowspan="1"><p>JOB-1</p></td><td colspan="1" rowspan="1"><p>Jobs</p></td><td colspan="1" rowspan="1"><p>Post a job by voice note (max 2 minutes) or text, with optional photos</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>JOB-2</p></td><td colspan="1" rowspan="1"><p>Jobs</p></td><td colspan="1" rowspan="1"><p>AI extracts job fields and asks for missing required fields</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>JOB-3</p></td><td colspan="1" rowspan="1"><p>Jobs</p></td><td colspan="1" rowspan="1"><p>Job is shown to providers whose category and service area match</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>JOB-4</p></td><td colspan="1" rowspan="1"><p>Jobs</p></td><td colspan="1" rowspan="1"><p>Seeker can close or delete a job; jobs auto-expire after 7 days</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>BID-1</p></td><td colspan="1" rowspan="1"><p>Bids</p></td><td colspan="1" rowspan="1"><p>Provider bids by voice or text with a required price type and amount</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>BID-2</p></td><td colspan="1" rowspan="1"><p>Bids</p></td><td colspan="1" rowspan="1"><p>Bidding is free; one bid per provider per job, editable</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>BID-3</p></td><td colspan="1" rowspan="1"><p>Bids</p></td><td colspan="1" rowspan="1"><p>Seeker can play voice bids and see provider rating, photos and distance</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>REV-1</p></td><td colspan="1" rowspan="1"><p>Reveal</p></td><td colspan="1" rowspan="1"><p>"Show number" deducts coins from the provider automatically</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>REV-2</p></td><td colspan="1" rowspan="1"><p>Reveal</p></td><td colspan="1" rowspan="1"><p>Max 3 reveals per job; provider sees "you are 1 of max 3"</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>REV-3</p></td><td colspan="1" rowspan="1"><p>Reveal</p></td><td colspan="1" rowspan="1"><p>Direct contact from a profile costs the same as a reveal</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>REV-4</p></td><td colspan="1" rowspan="1"><p>Reveal</p></td><td colspan="1" rowspan="1"><p>Report a bad lead within 48 hours; automatic refund for the first claims, admin review after</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>REV-5</p></td><td colspan="1" rowspan="1"><p>Reveal</p></td><td colspan="1" rowspan="1"><p>Never charge twice for the same seeker-provider pair within 30 days</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>COIN-1</p></td><td colspan="1" rowspan="1"><p>Coins</p></td><td colspan="1" rowspan="1"><p>Wallet with balance and full transaction history</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>COIN-2</p></td><td colspan="1" rowspan="1"><p>Coins</p></td><td colspan="1" rowspan="1"><p>Starter coins on profile completion</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>COIN-3</p></td><td colspan="1" rowspan="1"><p>Coins</p></td><td colspan="1" rowspan="1"><p>Manual top-up: provider sends money to Servio's JazzCash/Easypaisa number, uploads the receipt screenshot, admin approves and coins are credited</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>COIN-4</p></td><td colspan="1" rowspan="1"><p>Coins</p></td><td colspan="1" rowspan="1"><p>Paid coins never expire; starter coins expire after 60 days</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>RATE-1</p></td><td colspan="1" rowspan="1"><p>Ratings</p></td><td colspan="1" rowspan="1"><p>Seeker rates a provider 1 to 5 stars after a reveal, with optional voice/text review</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>RATE-2</p></td><td colspan="1" rowspan="1"><p>Ratings</p></td><td colspan="1" rowspan="1"><p>Only seekers who revealed that provider can rate them</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>NOTIF-1</p></td><td colspan="1" rowspan="1"><p>Notifications</p></td><td colspan="1" rowspan="1"><p>Web push for new jobs, bids and reveals (Android)</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>NOTIF-2</p></td><td colspan="1" rowspan="1"><p>Notifications</p></td><td colspan="1" rowspan="1"><p>WhatsApp message for reveals and top-up approval</p></td><td colspan="1" rowspan="1"><p>P1</p></td></tr><tr><td colspan="1" rowspan="1"><p>ADM-1</p></td><td colspan="1" rowspan="1"><p>Admin</p></td><td colspan="1" rowspan="1"><p>Approve top-ups, review refund claims, manage categories and areas</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>ADM-2</p></td><td colspan="1" rowspan="1"><p>Admin</p></td><td colspan="1" rowspan="1"><p>Suspend users, remove jobs, bids and reviews</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr><tr><td colspan="1" rowspan="1"><p>ADM-3</p></td><td colspan="1" rowspan="1"><p>Admin</p></td><td colspan="1" rowspan="1"><p>Dashboard of key metrics from section 4</p></td><td colspan="1" rowspan="1"><p>P1</p></td></tr><tr><td colspan="1" rowspan="1"><p>LANG-1</p></td><td colspan="1" rowspan="1"><p>Language</p></td><td colspan="1" rowspan="1"><p>Interface in Urdu (default), English and Roman Urdu</p></td><td colspan="1" rowspan="1"><p>P0</p></td></tr></tbody></table>

## 8\. Business model and coin economy

Providers pay a small, fixed fee in coins each time a seeker reveals their number; everything else is free in v1. The fee is set at about 3–5% of a typical job (PKR 500–3,000), so one job always pays for many leads.

### Coin pricing (starting values, to test)

<table style="min-width: 75px;"><colgroup><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Item</p></th><th colspan="1" rowspan="1"><p>Coins</p></th><th colspan="1" rowspan="1"><p>PKR</p></th></tr><tr><td colspan="1" rowspan="1"><p>1 coin</p></td><td colspan="1" rowspan="1"><p>1</p></td><td colspan="1" rowspan="1"><p>10</p></td></tr><tr><td colspan="1" rowspan="1"><p>Small pack</p></td><td colspan="1" rowspan="1"><p>20</p></td><td colspan="1" rowspan="1"><p>200</p></td></tr><tr><td colspan="1" rowspan="1"><p>Medium pack</p></td><td colspan="1" rowspan="1"><p>50</p></td><td colspan="1" rowspan="1"><p>500</p></td></tr><tr><td colspan="1" rowspan="1"><p>Large pack</p></td><td colspan="1" rowspan="1"><p>100</p></td><td colspan="1" rowspan="1"><p>1,000</p></td></tr><tr><td colspan="1" rowspan="1"><p>Contact reveal or direct contact (flat, all categories)</p></td><td colspan="1" rowspan="1"><p>5</p></td><td colspan="1" rowspan="1"><p>50</p></td></tr><tr><td colspan="1" rowspan="1"><p>Starter coins on profile completion</p></td><td colspan="1" rowspan="1"><p>40</p></td><td colspan="1" rowspan="1"><p>free</p></td></tr></tbody></table>

### Fair-lead rules (fixing Bark's main complaints)

Bark's reviews show providers being charged for fake or unresponsive leads ([ProductReview](https://www.productreview.com.au/listings/barkcom)), refused refunds, and confusing credit pricing ([Medium](https://medium.com/@kcelestin375/how-much-do-bark-leads-cost-2023-update-278b2769efb1)). Servio's rules:

1.  **Price shown in rupees before it is charged:** "This contact costs 5 coins (PKR 50)."

2.  **Automatic refund for bad leads:** wrong, switched-off or unreachable numbers are refunded on report.

3.  **Max 3 reveals per job,** so each lead keeps its value.

4.  **Paid coins never expire.**

5.  **Seeker quality score:** seekers who reveal many providers but never hire get limited to 1 reveal per job.

6.  **No double charge** for the same seeker and provider within 30 days.

### Revenue streams

<table style="min-width: 75px;"><colgroup><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Stream</p></th><th colspan="1" rowspan="1"><p>Release</p></th><th colspan="1" rowspan="1"><p>How it works</p></th></tr><tr><td colspan="1" rowspan="1"><p>Contact reveals</p></td><td colspan="1" rowspan="1"><p>v1</p></td><td colspan="1" rowspan="1"><p>5 coins per reveal or direct contact</p></td></tr><tr><td colspan="1" rowspan="1"><p>Profile boost</p></td><td colspan="1" rowspan="1"><p>v2</p></td><td colspan="1" rowspan="1"><p>Top of the list in a category and area for 24 hours or 7 days</p></td></tr><tr><td colspan="1" rowspan="1"><p>Verified badge</p></td><td colspan="1" rowspan="1"><p>v2</p></td><td colspan="1" rowspan="1"><p>Yearly fee; CNIC check and photo verification</p></td></tr><tr><td colspan="1" rowspan="1"><p>Servio Pro</p></td><td colspan="1" rowspan="1"><p>v2</p></td><td colspan="1" rowspan="1"><p>Monthly pack, e.g. PKR 999 for 25 reveals + priority placement</p></td></tr><tr><td colspan="1" rowspan="1"><p>Category pricing</p></td><td colspan="1" rowspan="1"><p>v2</p></td><td colspan="1" rowspan="1"><p>Higher reveal price for high-value jobs such as AC installation</p></td></tr><tr><td colspan="1" rowspan="1"><p>Local shop ads</p></td><td colspan="1" rowspan="1"><p>Later</p></td><td colspan="1" rowspan="1"><p>Hardware and electrical shops promote to seekers</p></td></tr></tbody></table>

### Payments

-   **v1:** manual top-up. Provider sends money to Servio's JazzCash or Easypaisa account, uploads a receipt screenshot, and an admin credits coins (target: within 2 hours, 9 am to 9 pm).

-   **v2:** automatic checkout via JazzCash/Easypaisa merchant accounts. Servio (SMC-Private Limited) applies now, as approval can take weeks.

-   Servio is a PWA, not a Play Store app, so Google Play billing rules on digital goods do not apply in v1 ([Google Play policy](https://support.google.com/googleplay/android-developer/contact/ppa)). Re-check this before publishing any store app.

## 9\. AI and voice pipeline

One Gemini 2.5 Flash call takes the voice recording directly and returns structured JSON, so there is no separate speech-to-text step. On the Punjabi FLEURS benchmark, Gemini Flash 2 scored 11.7% word error rate versus 92.9% for Whisper Large v3 ([ElevenLabs benchmark](https://elevenlabs.io/nl/speech-to-text/punjabi)), so Whisper is not used for Punjabi.

### Pipeline

1.  **Record:** browser MediaRecorder captures audio as Opus/WebM (about 16 kbps, mono); max 60 seconds per answer, 2 minutes per job post.

2.  **Upload:** file goes to object storage; the Django backend queues a job.

3.  **Understand:** Gemini 2.5 Flash receives the audio + a prompt with the expected schema, the category list and area list, and returns JSON plus an Urdu transcript.

4.  **Validate:** backend checks the JSON against the schema, maps categories and areas to known IDs, and flags low-confidence fields.

5.  **Confirm:** the user sees the card and confirms or re-records fields. Nothing is published without confirmation.

6.  **Screen:** transcripts of job posts and bids are checked for phone numbers and abusive words (section 13).

### What the AI extracts

<table style="min-width: 50px;"><colgroup><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Input</p></th><th colspan="1" rowspan="1"><p>Fields</p></th></tr><tr><td colspan="1" rowspan="1"><p>Provider onboarding</p></td><td colspan="1" rowspan="1"><p>name, categories[], service_areas[], experience_years, price_min, price_max, availability, bio_urdu</p></td></tr><tr><td colspan="1" rowspan="1"><p>Job post</p></td><td colspan="1" rowspan="1"><p>category, problem_summary_urdu, area, urgency (now / today / this week), preferred_time, budget, missing_fields[]</p></td></tr><tr><td colspan="1" rowspan="1"><p>Voice bid</p></td><td colspan="1" rowspan="1"><p>price_type (fixed / range / visit_first), price, visit_charge, message_summary_urdu, contains_phone_number</p></td></tr></tbody></table>

### Model choices

<table style="min-width: 100px;"><colgroup><col><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Job</p></th><th colspan="1" rowspan="1"><p>Primary</p></th><th colspan="1" rowspan="1"><p>Fallback</p></th><th colspan="1" rowspan="1"><p>Cost</p></th></tr><tr><td colspan="1" rowspan="1"><p>Voice to structured JSON (Urdu + Punjabi)</p></td><td colspan="1" rowspan="1"><p>Gemini 2.5 Flash (<a target="_blank" rel="noopener noreferrer nofollow" href="https://developer.puter.com/tutorials/gemini-api-pricing/">pricing</a>)</p></td><td colspan="1" rowspan="1"><p>Gemini 2.5 Flash-Lite</p></td><td colspan="1" rowspan="1"><p>About $1.00 per million audio tokens; a 3-minute onboarding costs roughly PKR 2</p></td></tr><tr><td colspan="1" rowspan="1"><p>Urdu-only transcription</p></td><td colspan="1" rowspan="1"><p>Gemini</p></td><td colspan="1" rowspan="1"><p>Groq Whisper Large v3 Turbo (<a target="_blank" rel="noopener noreferrer nofollow" href="https://eesel.ai/blog/groq-pricing">pricing</a>)</p></td><td colspan="1" rowspan="1"><p>$0.04 per audio hour</p></td></tr><tr><td colspan="1" rowspan="1"><p>Onboarding questions</p></td><td colspan="1" rowspan="1"><p>Pre-recorded audio clips</p></td><td colspan="1" rowspan="1"><p>Gemini TTS</p></td><td colspan="1" rowspan="1"><p>Free</p></td></tr><tr><td colspan="1" rowspan="1"><p>Text summaries and moderation</p></td><td colspan="1" rowspan="1"><p>Gemini 2.5 Flash-Lite</p></td><td colspan="1" rowspan="1"><p>OpenAI (existing credits)</p></td><td colspan="1" rowspan="1"><p>Fractions of a rupee</p></td></tr></tbody></table>

**Privacy note:** Gemini's free tier may use inputs to improve Google's products. Use the free tier for development only; switch to the paid tier before public users join, and say how voice is processed in the privacy policy.

**Quality check in week 1:** record 30 real samples (Punjabi and Urdu, noisy bazaar audio) from Depalpur and Okara and measure how often the extracted fields are correct before relying on the pipeline.

## 10\. Language, UX and accessibility

Every screen must be usable by someone who reads little: one main action per screen, icons with every label, and audio help.

**Language**

-   Interface in Urdu (default, right-to-left, Nastaliq font such as Noto Nastaliq Urdu), English, and Roman Urdu; switch on the first screen and in settings.

-   Voice input accepted in Urdu and Punjabi in every language mode.

-   AI-generated text (bios, summaries) shown in the user's chosen script.

**UX rules**

-   One primary action per screen, a large button at the bottom (thumb reach).

-   Every category has a clear icon; categories are picked by tapping, never by typing.

-   A 🔊 button on key screens plays a short spoken explanation.

-   Hold-to-record mic button that looks and behaves like WhatsApp's.

-   Show progress during onboarding ("Question 3 of 6").

-   Prices always in PKR, and coins always shown with their PKR value.

-   Error messages in plain words with a next step, never codes.

**Performance on low-end phones**

-   First load under 300 KB of JavaScript where possible; works on 3G.

-   Photos compressed on the phone before upload; voice in Opus at low bitrate.

-   Offline-tolerant: recordings are kept locally and retried if the upload fails.

**PWA install**

-   Users arrive through a WhatsApp link that opens the PWA directly.

-   A simple "Add Servio to your home screen" prompt with a picture of what to tap.

-   Web push works on Android Chrome; on iPhone it needs the app added to the home screen, which is acceptable for this market.

## 11\. Tech stack and architecture

Next.js PWA on the front end, Django REST API on the back end, PostgreSQL for data, a task queue for AI jobs, and object storage for audio and photos.

<table style="min-width: 75px;"><colgroup><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Layer</p></th><th colspan="1" rowspan="1"><p>Choice</p></th><th colspan="1" rowspan="1"><p>Notes</p></th></tr><tr><td colspan="1" rowspan="1"><p>Front end</p></td><td colspan="1" rowspan="1"><p>Next.js (App Router) + Tailwind CSS, PWA via a service worker (e.g. Serwist)</p></td><td colspan="1" rowspan="1"><p>RTL support for Urdu; next-intl for the 3 languages</p></td></tr><tr><td colspan="1" rowspan="1"><p>Back end</p></td><td colspan="1" rowspan="1"><p>Django + Django REST Framework</p></td><td colspan="1" rowspan="1"><p>Django admin as the v1 admin panel</p></td></tr><tr><td colspan="1" rowspan="1"><p>Database</p></td><td colspan="1" rowspan="1"><p>PostgreSQL</p></td><td colspan="1" rowspan="1"><p>Wallet balances updated inside DB transactions</p></td></tr><tr><td colspan="1" rowspan="1"><p>Background jobs</p></td><td colspan="1" rowspan="1"><p>Celery + Redis</p></td><td colspan="1" rowspan="1"><p>AI processing, notifications, refunds, job expiry</p></td></tr><tr><td colspan="1" rowspan="1"><p>File storage</p></td><td colspan="1" rowspan="1"><p>S3-compatible storage (e.g. Cloudflare R2)</p></td><td colspan="1" rowspan="1"><p>Audio and photos; signed URLs</p></td></tr><tr><td colspan="1" rowspan="1"><p>AI</p></td><td colspan="1" rowspan="1"><p>Gemini 2.5 Flash / Flash-Lite API</p></td><td colspan="1" rowspan="1"><p>See section 9</p></td></tr><tr><td colspan="1" rowspan="1"><p>OTP and WhatsApp messages</p></td><td colspan="1" rowspan="1"><p>WhatsApp Cloud API (authentication template) + an SMS gateway fallback</p></td><td colspan="1" rowspan="1"><p>About $0.01 per authentication message in Pakistan (<a target="_blank" rel="noopener noreferrer nofollow" href="https://chatmaxima.com/whatsapp-api-pricing/pakistan/">ChatMaxima</a>)</p></td></tr><tr><td colspan="1" rowspan="1"><p>Push notifications</p></td><td colspan="1" rowspan="1"><p>Web Push (VAPID)</p></td><td colspan="1" rowspan="1"><p>Android Chrome; iPhone after home-screen install</p></td></tr><tr><td colspan="1" rowspan="1"><p>Hosting</p></td><td colspan="1" rowspan="1"><p>Front end on Vercel (free tier); back end on a small VPS (e.g. Hetzner or DigitalOcean) with Docker</p></td><td colspan="1" rowspan="1"><p>Keeps monthly cost low</p></td></tr><tr><td colspan="1" rowspan="1"><p>Monitoring</p></td><td colspan="1" rowspan="1"><p>Sentry (free tier) + simple uptime check</p></td><td colspan="1" rowspan="1"><p></p></td></tr></tbody></table>

**API style:** REST + JSON, JWT access tokens with refresh tokens, idempotency keys on every coin-moving endpoint (reveal, refund, top-up approval).

&#91;embedded content: Servio v1 architecture · 9 components\]

The API answers fast and hands slow work (AI, WhatsApp, push) to the worker, so a weak connection never waits on Gemini.

## 12\. Data model

Coins move only through an append-only ledger; a wallet balance is always the sum of its ledger entries.

<table style="min-width: 75px;"><colgroup><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Entity</p></th><th colspan="1" rowspan="1"><p>Key fields</p></th><th colspan="1" rowspan="1"><p>Notes</p></th></tr><tr><td colspan="1" rowspan="1"><p>User</p></td><td colspan="1" rowspan="1"><p>id, phone, email, name, language (ur / en / roman_ur), roles, status, created_at</p></td><td colspan="1" rowspan="1"><p>Phone or email unique</p></td></tr><tr><td colspan="1" rowspan="1"><p>OTPCode</p></td><td colspan="1" rowspan="1"><p>user_or_phone, code_hash, channel (whatsapp / sms / email), expires_at, attempts</p></td><td colspan="1" rowspan="1"><p>Rate-limited</p></td></tr><tr><td colspan="1" rowspan="1"><p>ProviderProfile</p></td><td colspan="1" rowspan="1"><p>user_id, bio_urdu, experience_years, price_min, price_max, availability, rating_avg, rating_count, quality_flags, is_live</p></td><td colspan="1" rowspan="1"><p>One per provider</p></td></tr><tr><td colspan="1" rowspan="1"><p>ProviderCategory</p></td><td colspan="1" rowspan="1"><p>provider_id, category_id</p></td><td colspan="1" rowspan="1"><p>Many-to-many</p></td></tr><tr><td colspan="1" rowspan="1"><p>ProviderArea</p></td><td colspan="1" rowspan="1"><p>provider_id, area_id</p></td><td colspan="1" rowspan="1"><p>Many-to-many</p></td></tr><tr><td colspan="1" rowspan="1"><p>Category</p></td><td colspan="1" rowspan="1"><p>id, name_ur, name_en, name_roman, icon, active</p></td><td colspan="1" rowspan="1"><p>Admin-editable</p></td></tr><tr><td colspan="1" rowspan="1"><p>Area</p></td><td colspan="1" rowspan="1"><p>id, name_ur, name_en, city (Depalpur / Okara), active</p></td><td colspan="1" rowspan="1"><p>Admin-editable</p></td></tr><tr><td colspan="1" rowspan="1"><p>MediaFile</p></td><td colspan="1" rowspan="1"><p>id, owner_id, kind (audio / photo), url, duration_or_size, transcript</p></td><td colspan="1" rowspan="1"><p>Linked from profiles, jobs, bids</p></td></tr><tr><td colspan="1" rowspan="1"><p>OnboardingAnswer</p></td><td colspan="1" rowspan="1"><p>provider_id, question_key, audio_id, extracted_json, confirmed</p></td><td colspan="1" rowspan="1"><p>Keeps raw answers for re-processing</p></td></tr><tr><td colspan="1" rowspan="1"><p>Job</p></td><td colspan="1" rowspan="1"><p>id, seeker_id, category_id, area_id, description_text, audio_id, ai_summary, urgency, budget, status (open / closed / expired), reveal_count, created_at, expires_at</p></td><td colspan="1" rowspan="1"><p>Max 3 reveals</p></td></tr><tr><td colspan="1" rowspan="1"><p>Bid</p></td><td colspan="1" rowspan="1"><p>id, job_id, provider_id, text, audio_id, price_type, price, visit_charge, flagged, status</p></td><td colspan="1" rowspan="1"><p>One per provider per job</p></td></tr><tr><td colspan="1" rowspan="1"><p>ContactReveal</p></td><td colspan="1" rowspan="1"><p>id, job_id (nullable for direct contact), seeker_id, provider_id, coins_charged, status (active / refunded), created_at</p></td><td colspan="1" rowspan="1"><p>Unique per seeker-provider within 30 days</p></td></tr><tr><td colspan="1" rowspan="1"><p>LeadReport</p></td><td colspan="1" rowspan="1"><p>reveal_id, reason (wrong_number / no_answer / spam), status, resolved_by</p></td><td colspan="1" rowspan="1"><p>Drives refunds</p></td></tr><tr><td colspan="1" rowspan="1"><p>Wallet</p></td><td colspan="1" rowspan="1"><p>provider_id, balance_paid, balance_starter</p></td><td colspan="1" rowspan="1"><p>Cached; ledger is the source of truth</p></td></tr><tr><td colspan="1" rowspan="1"><p>CoinTransaction</p></td><td colspan="1" rowspan="1"><p>id, wallet_id, type (topup / starter / reveal / refund / boost / adjustment), amount, reference_id, created_by, created_at</p></td><td colspan="1" rowspan="1"><p>Append-only</p></td></tr><tr><td colspan="1" rowspan="1"><p>TopUpRequest</p></td><td colspan="1" rowspan="1"><p>id, provider_id, amount_pkr, method (jazzcash / easypaisa), receipt_image_id, transaction_ref, status, reviewed_by</p></td><td colspan="1" rowspan="1"><p>Manual flow in v1</p></td></tr><tr><td colspan="1" rowspan="1"><p>Review</p></td><td colspan="1" rowspan="1"><p>id, reveal_id, seeker_id, provider_id, stars, text, audio_id, hired (yes / no)</p></td><td colspan="1" rowspan="1"><p>Only after a reveal</p></td></tr><tr><td colspan="1" rowspan="1"><p>Notification</p></td><td colspan="1" rowspan="1"><p>id, user_id, type, channel (push / whatsapp), payload, sent_at, read_at</p></td><td colspan="1" rowspan="1"><p></p></td></tr><tr><td colspan="1" rowspan="1"><p>SeekerScore</p></td><td colspan="1" rowspan="1"><p>seeker_id, reveals_count, hires_count, reports_against</p></td><td colspan="1" rowspan="1"><p>Limits low-quality seekers</p></td></tr></tbody></table>

## 13\. Trust, safety and anti-leakage

The business only works if phone numbers are revealed through Servio, so every place a number could slip through is screened.

**Anti-leakage**

-   Text in jobs, bids, bios and reviews is scanned for Pakistani phone formats (03xx-xxxxxxx, +92, spaced or written-out digits, Urdu digits ۰–۹).

-   Voice notes are transcribed and scanned the same way; a bid that contains a number is held, the number is removed from the summary, and the voice note is hidden until an admin reviews it.

-   Repeat offenders get a warning, then a suspension.

-   Profile photos and work photos are checked for visible phone numbers (P1, by AI image check).

**Trust**

-   Seekers and providers verify their phone number by OTP.

-   Ratings only from seekers who revealed that provider.

-   Report buttons on jobs, bids, profiles and reviews.

-   Verified badge with CNIC check in v2.

**Fraud and abuse**

-   OTP rate limits per number, device and IP.

-   Seeker quality score limits reveals for seekers who never hire.

-   Top-up receipts are checked against the JazzCash/Easypaisa transaction ID; each ID can be used once.

-   Admin actions on coins are logged in the ledger with the admin's ID.

**Privacy and legal**

-   Phone numbers shown only after a reveal.

-   Privacy policy and terms in Urdu and English, covering voice recordings and AI processing.

-   Users can delete their account and recordings.

-   Align with PECA 2016 and Pakistan's data-protection rules; confirm with a lawyer before public launch.

## 14\. Operating costs

The test should run for under PKR 10,000 a month. Figures are approximate, at about PKR 280 per USD, for the 60-day targets in section 4 (150 providers, 400 seekers, 250 jobs).

<table style="min-width: 75px;"><colgroup><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Item</p></th><th colspan="1" rowspan="1"><p>Unit cost</p></th><th colspan="1" rowspan="1"><p>Monthly estimate</p></th></tr><tr><td colspan="1" rowspan="1"><p>WhatsApp authentication OTP</p></td><td colspan="1" rowspan="1"><p>About $0.01 (≈ PKR 3) per message</p></td><td colspan="1" rowspan="1"><p>~1,100 OTPs ≈ PKR 3,100</p></td></tr><tr><td colspan="1" rowspan="1"><p>SMS fallback</p></td><td colspan="1" rowspan="1"><p>Depends on gateway</p></td><td colspan="1" rowspan="1"><p>Budget PKR 1,000</p></td></tr><tr><td colspan="1" rowspan="1"><p>AI: provider onboarding</p></td><td colspan="1" rowspan="1"><p>≈ PKR 2 per onboarding</p></td><td colspan="1" rowspan="1"><p>≈ PKR 300</p></td></tr><tr><td colspan="1" rowspan="1"><p>AI: jobs, bids, moderation</p></td><td colspan="1" rowspan="1"><p>Under PKR 1 each</p></td><td colspan="1" rowspan="1"><p>≈ PKR 500</p></td></tr><tr><td colspan="1" rowspan="1"><p>Back-end VPS</p></td><td colspan="1" rowspan="1"><p>≈ $6–12</p></td><td colspan="1" rowspan="1"><p>≈ PKR 2,500</p></td></tr><tr><td colspan="1" rowspan="1"><p>Front-end hosting (Vercel)</p></td><td colspan="1" rowspan="1"><p>Free tier</p></td><td colspan="1" rowspan="1"><p>PKR 0</p></td></tr><tr><td colspan="1" rowspan="1"><p>File storage (Cloudflare R2)</p></td><td colspan="1" rowspan="1"><p>Free up to 10 GB</p></td><td colspan="1" rowspan="1"><p>PKR 0</p></td></tr><tr><td colspan="1" rowspan="1"><p>Domain, monitoring</p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p>≈ PKR 500</p></td></tr><tr><td colspan="1" rowspan="1"><p><strong>Total</strong></p></td><td colspan="1" rowspan="1"><p></p></td><td colspan="1" rowspan="1"><p><strong>≈ PKR 8,000</strong></p></td></tr></tbody></table>

**Cost per new provider:** under PKR 10 (OTP + AI + storage). Starter coins cost nothing in cash, so 40 free coins is affordable.

**Break-even (infrastructure only):** about 160 paid reveals a month at PKR 50.

## 15\. Risks and mitigations

The biggest risk is not technical: it is getting enough providers and seekers in two small towns at the same time.

<table style="min-width: 75px;"><colgroup><col><col><col></colgroup><tbody><tr><th colspan="1" rowspan="1"><p>Risk</p></th><th colspan="1" rowspan="1"><p>Impact</p></th><th colspan="1" rowspan="1"><p>Mitigation</p></th></tr><tr><td colspan="1" rowspan="1"><p>Too few providers or jobs (liquidity)</p></td><td colspan="1" rowspan="1"><p>High</p></td><td colspan="1" rowspan="1"><p>Onboard providers in person in bazaars; partner with hardware and electrical shops; referral coins; launch Depalpur first if Okara is slow</p></td></tr><tr><td colspan="1" rowspan="1"><p>Providers refuse to pay for leads</p></td><td colspan="1" rowspan="1"><p>High</p></td><td colspan="1" rowspan="1"><p>Concierge test before launch (section 16); generous starter coins; low PKR 50 price; refunds</p></td></tr><tr><td colspan="1" rowspan="1"><p>Contact leakage (numbers shared in bids)</p></td><td colspan="1" rowspan="1"><p>High</p></td><td colspan="1" rowspan="1"><p>Text and voice screening, warnings, suspensions (section 13)</p></td></tr><tr><td colspan="1" rowspan="1"><p>Voice AI misreads Punjabi in noisy audio</p></td><td colspan="1" rowspan="1"><p>Medium</p></td><td colspan="1" rowspan="1"><p>Week-1 test with real samples; confirmation card; typed fallback; re-record per field</p></td></tr><tr><td colspan="1" rowspan="1"><p>Fake or time-wasting seekers drain provider coins</p></td><td colspan="1" rowspan="1"><p>Medium</p></td><td colspan="1" rowspan="1"><p>Seeker OTP, max 3 reveals per job, seeker quality score, automatic refunds</p></td></tr><tr><td colspan="1" rowspan="1"><p>Repeat jobs move off the platform</p></td><td colspan="1" rowspan="1"><p>Medium</p></td><td colspan="1" rowspan="1"><p>Accepted by the model (charge per new customer); keep value through ratings, boosts and Servio Pro</p></td></tr><tr><td colspan="1" rowspan="1"><p>Manual top-up is slow</p></td><td colspan="1" rowspan="1"><p>Medium</p></td><td colspan="1" rowspan="1"><p>Approval target under 2 hours; WhatsApp alert to admin; move to automatic checkout in v2</p></td></tr><tr><td colspan="1" rowspan="1"><p>Merchant account approval delays</p></td><td colspan="1" rowspan="1"><p>Medium</p></td><td colspan="1" rowspan="1"><p>Apply now with SMC registration; manual top-up until approved</p></td></tr><tr><td colspan="1" rowspan="1"><p>WhatsApp API price rises</p></td><td colspan="1" rowspan="1"><p>Low</p></td><td colspan="1" rowspan="1"><p>SMS fallback; OTP only at signup and new device</p></td></tr><tr><td colspan="1" rowspan="1"><p>Gemini free-tier limits or data use</p></td><td colspan="1" rowspan="1"><p>Low</p></td><td colspan="1" rowspan="1"><p>Paid tier before public launch; Flash-Lite and Groq fallbacks</p></td></tr><tr><td colspan="1" rowspan="1"><p>Tight 4-week timeline with 2 people</p></td><td colspan="1" rowspan="1"><p>High</p></td><td colspan="1" rowspan="1"><p>Strict v1 scope (section 5); AI coding tools; cut P1 items first</p></td></tr></tbody></table>

## 16\. Validation plan and 4-week build plan

Run a manual "concierge" test in Depalpur while building, so the business model is tested with real money before launch in the first week of December.

### Concierge test (runs in parallel, weeks 1–3)

-   Set up a Servio WhatsApp Business number and Facebook page for Depalpur.

-   Collect 20–30 providers in person (bazaar, hardware shops).

-   Collect jobs from seekers by voice note on WhatsApp and forward them to matching providers.

-   Charge PKR 50 per number via JazzCash.

-   Record: how many providers pay, how many leads turn into jobs, why people say no.

-   Decision gate end of week 3: if fewer than 5 providers pay, revisit pricing or the model before launch.

### Build plan

**Week 1 (Nov 2–8): foundations**

-   Repo, Next.js PWA shell, Django API, PostgreSQL, Docker, hosting

-   Auth with WhatsApp OTP + SMS fallback

-   Urdu/English/Roman Urdu setup with RTL

-   Gemini voice-to-JSON prototype; test on 30 real Punjabi/Urdu samples

-   Record the onboarding question audio clips

**Week 2 (Nov 9–15): provider side**

-   Voice onboarding flow + profile confirmation card

-   Photo upload with compression

-   Categories and areas (admin-editable)

-   Wallet, coin ledger, starter coins

**Week 3 (Nov 16–22): seeker side and lead loop**

-   Job post by voice/text with AI extraction and follow-up question

-   Job matching and web push notifications

-   Voice/text bids with price

-   Contact reveal with auto-deduct, max 3 per job, direct contact

-   Phone-number screening on text and voice

**Week 4 (Nov 23–29): money, trust, polish**

-   Manual top-up with receipt upload + admin approval

-   Lead reports and refunds

-   Ratings and reviews

-   Admin panel actions; basic metrics

-   Privacy policy and terms (Urdu + English)

-   Test with 10 providers and 10 seekers from Okara and Depalpur; fix issues

**Launch (Dec 1–7)**

-   Soft launch in Depalpur and Okara; onboard concierge-test providers first

-   Daily review of metrics from section 4

## 17\. Open questions

-   Final reveal price: keep PKR 50 flat, or adjust after the concierge test?

-   Starter coins: 40 is proposed; confirm the number and the 60-day expiry.

-   How many automatic refunds per provider per month before admin review is required?

-   Which SMS gateway for the OTP fallback?

-   Who records the onboarding voice clips (Urdu and Punjabi versions)?

-   Exact list of areas and mohallas for Depalpur and Okara.

-   Is there a visit-charge convention providers already use locally?

-   Brand assets: logo, colours, domain (e.g. servio.pk).

-   Lawyer review of terms, privacy policy and the coin model before public launch.

## Sources

-   [Supertasker on the App Store](https://apps.apple.com/at/app/supertasker-pk/id1534995064?l=en-GB)

-   [FixDar on Dealroom](https://app.dealroom.co/companies/fixdar)

-   [Mahir Company on GetLatka](https://getlatka.com/companies/mahircompany.com)

-   [Urban Company business model (StartupTalky)](https://startuptalky.com/urban-company-success-story)

-   [Thumbtack's two-sided marketplace (Think Insights)](https://thinkinsights.net/digital-transformation/thumbtacks-two-sided-marketplace)

-   [Thumbtack business model history (Kreezalid)](https://www2.kreezalid.com/thumbtack-business-model)

-   [Bark overview (The GTM Directory)](https://thegtmdirectory.com/tools/bark)

-   [Bark reviews (ProductReview)](https://www.productreview.com.au/listings/barkcom)

-   [Bark lead costs (Medium)](https://medium.com/@kcelestin375/how-much-do-bark-leads-cost-2023-update-278b2769efb1)

-   [Punjabi speech-to-text benchmark (ElevenLabs)](https://elevenlabs.io/nl/speech-to-text/punjabi)

-   [Gemini API pricing (Puter)](https://developer.puter.com/tutorials/gemini-api-pricing/)

-   [Groq pricing (eesel)](https://eesel.ai/blog/groq-pricing)

-   [WhatsApp API pricing in Pakistan (ChatMaxima)](https://chatmaxima.com/whatsapp-api-pricing/pakistan/)

-   [Google Play payments policy](https://support.google.com/googleplay/android-developer/contact/ppa)