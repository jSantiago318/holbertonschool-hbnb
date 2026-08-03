# HBnB Part 4 — Simple Web Client

A front end for the [Part 3](../part3/) API, in plain HTML5, CSS3 and
JavaScript ES6. No framework, no build step, no dependencies.

## Run it

Two servers: the API on **5000**, the client on **8000**. The port matters —
the API only allows `http://127.0.0.1:8000` and `http://localhost:8000` as
CORS origins.

**Terminal 1 — the API:**

```bash
cd part3
source venv/bin/activate
python run.py
sqlite3 instance/development.db < sql/seed.sql   # first run only
```

**Terminal 2 — the client:**

```bash
cd part4
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open <http://127.0.0.1:8000/index.html>.

Sign in with the seeded administrator: **admin@hbnb.io** / **admin1234**.

> Opening the files directly with `file://` will not work. The browser sends
> `Origin: null`, which no CORS policy short of `*` accepts.

## Pages

| Page | What it does |
| ---- | ------------ |
| `index.html` | Lists every place as a card, with a price filter. |
| `login.html` | Signs in and stores the JWT in a cookie. |
| `place.html?id=<place_id>` | One place: host, price, description, amenities, reviews, and the review form when signed in. |
| `add_review.html?id=<place_id>` | Standalone review form; sends you back to the index if you are not signed in. |

All four validate clean on the [W3C validator](https://validator.w3.org/nu/)
— 0 errors and 0 warnings — and `styles.css` has 0 errors on the
[CSS validator](https://jigsaw.w3.org/css-validator/).

## How it works

`scripts.js` serves every page. Each page tags itself with `data-page` on
`<body>`, and one dispatcher at the bottom of the file runs only that page's
setup. That keeps a single `<script>` tag per page, as the base files had,
without every page running every handler.

**Session.** Login POSTs to `/api/v1/auth/login`; on success the token goes
into a `token` cookie and the browser moves to `index.html`. `apiFetch()`
attaches `Authorization: Bearer <token>` to every later call when the cookie
is present. The nav shows **Login** when signed out and **Log out** when
signed in.

**Filtering is client-side.** The places are fetched once; changing the price
dropdown toggles `display` on the cards already in the DOM. No request, no
reload. Options are $10, $50, $100 and All.

**Review authors.** The API returns only `user_id` on a review, so the place
page also fetches `/api/v1/users/` and joins names on the client. If that call
fails the reviews still render, with "A guest" as the author.

## Testing it by hand

| Try this | Expected |
| -------- | -------- |
| Log in with `admin@hbnb.io` / `admin1234` | Redirected to the index; nav shows **Log out** |
| Log in with a wrong password | Stays put, shows "Invalid credentials" |
| Open the index signed out | Places still listed; nav shows **Login** |
| Pick **$10** in the filter | Only places at $10 or less remain |
| Click **View Details** | Place page with host, price, amenities and reviews |
| Open a place signed out | No review form, just "Log in to write a review" |
| Submit a review signed in | "Review submitted", and it appears in the list |
| Review the same place twice | "You have already reviewed this place" |
| Review your own place | "You cannot review your own place" |
| Open `add_review.html` signed out | Bounced straight to `index.html` |
| Open `place.html?id=nonsense` | "That place does not exist." |

To confirm the token is stored: DevTools → Application → Cookies →
`http://127.0.0.1:8000` → `token`.

## Layout

```text
index.html        list of places, price filter
login.html        login form
place.html        place details, reviews, inline review form
add_review.html   standalone review form
styles.css        all styles
scripts.js        all behaviour, one section per page
images/           logo.png, icon.png (favicon), icon_wifi/bath/bed.png
```

The three small icons label amenities on the place page, matched by keyword —
Wi-Fi gets the wifi icon, pool and bath get the bath icon, beds and rooms get
the bed icon.

## Notes on the code

**Rendering uses `textContent`, not `innerHTML`.** Every value that comes back
from the API — place titles, descriptions, review text, user names — is put on
the page as text. A place titled `<img onerror=...>` renders as those
characters instead of running. This matters more than usual here: the token
cookie has to be readable by JavaScript for the project's session scheme to
work, so it is not `HttpOnly`, and an XSS bug would hand it over.

**The cookie is `SameSite=Strict`**, and gains `Secure` automatically when the
page is served over HTTPS.

**The client never trusts its own checks.** Hiding the review form from signed-out
visitors is a courtesy, not a control — the API refuses the request anyway
(`401`), as do the ownership rules (`403`). The UI just avoids offering
something that would be refused.

## Two places the brief contradicts itself

- The Part 4 intro says the index filters **by country** and redirects
  signed-out visitors to the login page. The detailed task says filter **by
  price** with options 10/50/100/All, and *show or hide the login link* rather
  than redirect. The detailed task is what is implemented — and the API has no
  country field to filter on.
- The task's example fetches places only when a token is present. Since
  `GET /places/` is public in Part 3, this fetches them either way, so a
  signed-out visitor sees the listing instead of an empty page. The token is
  still sent when there is one.
