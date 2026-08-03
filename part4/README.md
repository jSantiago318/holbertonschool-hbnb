# HBnB Part 4

A web page for the [part 3](../part3/) API. Plain HTML, CSS and JavaScript.
No framework, nothing to build.

## Run it

You need two servers. The API on port 5000, the web page on port 8000.
The port matters, because the API only accepts requests coming from port 8000.

First terminal, the API:

```bash
cd part3
source venv/bin/activate
python run.py
sqlite3 instance/development.db < sql/seed.sql   # first time only
```

Second terminal, the web page:

```bash
cd part4
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open <http://127.0.0.1:8000/index.html>.

Log in with `admin@hbnb.io` and the password `admin1234`.

Do not open the files by double clicking them. The browser blocks the API
calls when a page is opened from your hard drive instead of a server.

## The pages

| File | What it shows |
| ---- | ------------- |
| `index.html` | All the places, as cards, with a price filter. |
| `login.html` | The login form. |
| `place.html?id=PLACE_ID` | One place, with its host, amenities and reviews. |
| `add_review.html?id=PLACE_ID` | A form for writing a review. |

All four pass the [W3C validator](https://validator.w3.org/nu/) with no errors
and no warnings. `styles.css` passes the CSS validator with no errors.

## Things to try

| Do this | You should see |
| ------- | -------------- |
| Log in with the right password | You land on the index, and the button says Log out |
| Log in with a wrong password | "Invalid credentials" |
| Open the index without logging in | The places still show, the button says Login |
| Pick $10 in the filter | Only the cheap places stay |
| Click View Details | The place page, with host, amenities and reviews |
| Open a place without logging in | No review form, just a link to log in |
| Write a review while logged in | "Review submitted", and it shows up below |
| Review the same place twice | "You have already reviewed this place" |
| Review your own place | "You cannot review your own place" |
| Open `add_review.html` without logging in | You get sent back to the index |
| Open `place.html?id=nonsense` | "That place does not exist." |

To check the token was saved: open DevTools, go to Application, then Cookies,
then `http://127.0.0.1:8000`, and look for `token`.

## Files

```text
index.html        the list of places
login.html        the login form
place.html        one place with its reviews
add_review.html   the review form on its own page
styles.css        all the styling
scripts.js        all the JavaScript
images/           logo, favicon and three small amenity icons
```

## How the JavaScript is organised

One file runs all four pages. Each page puts a `data-page` name on its `<body>`
tag, and the code at the bottom of `scripts.js` runs only the setup that page
needs. That keeps one script tag per page, like the starter files had.

When you log in, the token goes into a cookie called `token`. After that every
request adds it as an `Authorization` header.

The price filter does not reload anything. The places are fetched once, and
changing the dropdown just hides and shows cards that are already there.

Reviews only come back with a `user_id`, so the place page also fetches the
list of users and matches the names itself.

## Two things worth knowing

Everything coming from the API is put on the page with `textContent`, not
`innerHTML`. So a place named `<script>...</script>` shows up as text instead
of running. This matters here because the token cookie has to be readable by
JavaScript for logins to work, which means a scripting hole would leak it.

Hiding the review form from logged out visitors is only for tidiness. The API
refuses those requests anyway. The page just avoids offering something that
would be rejected.

## Where the instructions disagreed with each other

The part 4 intro says the index filters by country and sends logged out
visitors to the login page. The detailed task says filter by price, with
options 10, 50, 100 and All, and just show or hide the login link. I followed
the detailed task. The API has no country field anyway.

The task example only fetches places when you are logged in. Anyone can read
places in part 3, so this fetches them either way. A logged out visitor sees
the list instead of a blank page.
