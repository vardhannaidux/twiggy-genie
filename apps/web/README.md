# Twiggy Genie web app

Next.js 16, TypeScript, Tailwind CSS 4, shadcn/ui, GSAP, Lenis, Motion, TanStack Query, React Hook Form and Zod.

## Set up

Needs Node 22 or later and the [backend](../../README.md#set-up) running.

```
cd apps/web
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000. `NEXT_PUBLIC_API_URL` is the backend's address and is fixed when the app is built.

Live at https://twiggy-genie-blond.vercel.app. Vercel deploys it from `main`, with the root directory set to `apps/web` and `NEXT_PUBLIC_API_URL` set to the backend's HTTPS address.

## Pages

| Page | What it does |
|---|---|
| `/` | Scroll-driven hero, how it works, a live taste demo, example requests, the safety rules, MCP address |
| `/signup`, `/login` | Accounts, with diet, allergies, address, city and budget |
| `/genie` | Chat with streamed answers, visible MCP tool calls, restaurant and dish cards, a live order card, voice, "My usual", and dishes that suit the time of day |
| `/menu` | Search, filter and order without the AI, for when it is busy |
| `/orders`, `/profile` | Tracking, cancelling, and changing diet, address or budget |

The cart, order review and tracking sit in a side column on large screens and in a bottom sheet on small ones. Phones get their main links as tabs under the thumb.

The taste demo works before sign-in, so it cannot ask the API. It uses twelve real dishes that `npm run sample` copies from the dataset. Its rules only illustrate the server's, and a browser test compares the two.

## How ordering stays safe

The server enforces every rule. The app adds these:

- An order needs a press on Confirm, or a typed yes in the chat. The dishes, total, address and delivery time are shown first.
- Above ₹2,000 or over budget, the server asks again. The second button ignores clicks for one second, so a double click cannot answer both questions.
- If the connection drops while ordering, pressing again reuses the same single-use id. It finds the first order rather than making another.
- Changing the cart or the profile cancels the review.
- Restaurant and AI text is only ever shown as plain text. A content security policy lets the page contact this site and the backend only.

The login token is kept in `localStorage`, because the API uses bearer tokens and no cookies. A script running on the page could read it, which is why the two points above matter.

## Live tracking

After an order, the server sends each status change to the page through one stream (`/api/orders/{id}/events`). The chat card and the tracker share it. If the stream cannot open, the page asks every five seconds instead.

## Time of day

A new chat offers two dishes for the current meal in India, such as idli at breakfast. They come from the server's search, so they are in your city, open, within budget and safe for your diet and allergies.

## A sleeping server

The free server sleeps after 15 minutes without a visit. By day it prevents this by visiting its own address every 10 minutes (`deploy/keep_awake.py`). It rests from 1 am to 7 am in India to save free hours, and a daily Vercel cron job (`vercel.json`, `/api/wake`) wakes it between 7:30 and 8:30 am.

If it is asleep, the site wakes it as soon as anyone opens a page, and says so if it takes more than three seconds. While it wakes, the host sometimes answers 502 at once instead of waiting, so the site keeps asking for up to 90 seconds. Pages that only read data then load by themselves. Anything that changes data, such as placing an order, is never sent again by itself.

## Voice

The microphone button turns speech into text in the message box, in English or Hindi. It never sends by itself, so you can check the words first. "Read replies aloud" is off until you turn it on.

This uses the browser's own speech tools, with no extra key or cost. Some browsers, including Chrome, may send the sound to their maker's servers to recognise it. Browsers that cannot listen do not show the button.

## Animation

| File in `src/components/animations` | Purpose |
|---|---|
| `FoodImageSequence.tsx` | Reusable: give it an image set and one caption for each view |
| `food-sequence-timeline.ts` | The GSAP timeline: crossfade and turn, round reveal, then a zoom into the rice |
| `HeroAnimation.tsx` | The hero's small answer to the mouse. Its entrance is CSS, so it shows before scripts load |
| `TextReveal.tsx` | Headings that rise line by line, or words that light up with the scroll |
| `ScrollReveal.tsx` | Brings in each `[data-reveal]` as it enters the screen |
| `ParallaxSection.tsx` | A frame that opens while its picture drifts |
| `SpinOnScroll.tsx` | The turning bowl at the end of the page |
| `inlay-steps.tsx` | The silver line that draws itself beside the four steps |
| `PageTransition.tsx` | The rise between pages, in CSS |
| `smooth-scroll.tsx` | Lenis, on the home page only and never on touch screens |
| `motion.ts` | Registers GSAP once, and runs animations only if the visitor accepts motion |

GSAP Flip moves the dishes in the taste demo. GSAP Observer hides the header while reading down. The four views are a sequence of pictures, not a 360 degree turn.

The hero is pinned with CSS `position: sticky`, so nothing jumps while loading. With reduced motion, the views appear as ordinary still pictures. The chat pages load no GSAP.

## Design

The look comes from Bidri ware, blackened metal inlaid with silver, made in Bidar near Hyderabad. Surfaces are dark metal and thin lines are silver. Saffron marks the next thing to do. Type is Anek, an Indian type family, stretched wide for headings.

The small dish drawings are silver inlay lines, drawn in code for each kind of dish (`src/components/food/dish-art.tsx`). They are not AI-made.

## AI-generated images

**The food images are illustrations made with AI. They are not photographs of any restaurant's dish.** The site says so on the pictures, in the footer, in the menu and under the chat.

They show seven real dishes from the dataset. They were made on 22 December 2026 with free tools and no paid credits. The biryani has four views:

| View | Made with | Reference |
|---|---|---|
| Front (master) | Qwen-Image-2512 | Text prompt only |
| Side | FLUX.1 Kontext [dev] | Front |
| Top | FLUX.1 Kontext [dev] | Front |
| Close-up | A crop of the front view, no new generation | Front |
| Bowl | The top view cut out of its background by code | Top |

- **Prompts and settings** are in each dish's `asset.json`.
- **Mobile versions** extend the plain backdrop above and below the bowl, using code rather than AI.
- **Known gap:** the side view is a low three-quarter angle, not the 45° asked for. The free daily limit ran out before a better one could be made.
- **Approval:** the owner approved all the images on 22 December 2026. New images appear on the site only when `"approved": true` is set in `asset.json`. Until then the hero has no pictures. To preview them locally, set `NEXT_PUBLIC_PREVIEW_UNAPPROVED_IMAGES=1`.
- **Video:** none was made. The hero does not need one.

**A different dish in each place.** The project owner made these six with Google Gemini and approved them on 22 December 2026:

| Dish | View | Shown in |
|---|---|---|
| Chilli Paneer | `side` | Hero, scene 2 |
| Veg Thali (Coastal) | `top` | Hero, scene 3 |
| Gulab Jamun | `close` | Hero, scene 4 |
| Dal Makhani | `top` | "Plain words in" section |
| Masala Dosa | `side` | "One yes, one order" tile |
| Pani Puri | `side` | Login and sign-up |

Each picture is framed so the corner with Gemini's visible mark is left out. The site still labels every picture as AI-made. The prompt and framing are in each dish's `asset.json`. If a dish has no approved image, its place falls back to the biryani.

To add or replace a dish, edit a folder in `assets/food` and run `npm run images`. It writes AVIF files at 16:9 and 4:5, and the cut-out bowl, to `public/assets/food`.

## Tests

```
npm run build:e2e
npm test
```

They use your installed Chrome against the real API, MCP server and a private PostgreSQL. `DATABASE_URL` is never used. Only the AI is replaced, by simple keyword rules. Each test starts in an empty browser, as an incognito window does, and fails on any unexpected console error or failed request.

**Testing with the real AI** uses your Gemini quota. Start the backend with `USE_REAL_AI=1 uv run python apps/web/e2e/backend.py` from the repository root, then run `npm test -- real-ai --project=desktop` with `REAL_AI=1`.

To run beside another copy, set `PORT` and `E2E_DATABASE` (such as `.cache/web-postgres-2`) for the backend, and `API_URL` and `WEB_URL` for the build and tests.

Results on 22 December 2026: all 54 tests passed on desktop, tablet (820 px) and mobile (Pixel 7). GitHub runs them again on every push. Tests ran in Chrome only, not Safari or Firefox. The voice tests use a stand-in for the speech engine, so a real microphone has not been tested. The tests include automatic accessibility checks (axe, WCAG 2.2 AA) on every page, with motion reduced.

The real AI conversation passed earlier that day, before the latest interface changes, and has not been repeated since.

Lighthouse for the home page, on one development computer: performance 91 on mobile and 90 on desktop, layout shift 0, largest paint 1.6 s and 1.2 s. Accessibility is 97, because Lighthouse measures the contrast of words that have not lit up yet.

## Screenshots

`SCREENSHOTS=1 npm test -- layout` refreshes them.

| Home | Chat | Second confirmation on a phone |
|---|---|---|
| ![Home page](screenshots/home-1-front-desktop.jpg) | ![Chat with search results](screenshots/genie-2-results-desktop.jpg) | ![Second confirmation](screenshots/genie-4-second-yes-mobile.jpg) |

| Taste demo | Menu on a phone | Sign up |
|---|---|---|
| ![Taste demo](screenshots/home-taste-desktop.jpg) | ![Menu on a phone](screenshots/menu-added-mobile.jpg) | ![Sign up](screenshots/signup-desktop.jpg) |
