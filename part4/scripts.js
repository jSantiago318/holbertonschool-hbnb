/*
 * HBnB — web client.
 *
 * One script serves every page. Each page tags itself with a `data-page`
 * attribute on <body>, and the dispatcher at the bottom runs only the setup
 * that page needs.
 *
 * Pages: index (list of places), login, place (details + reviews),
 * add-review (standalone review form).
 */

'use strict';

/** Base URL of the Part 3 API. Change the port here if you move the API. */
const API_BASE_URL = 'http://127.0.0.1:5000/api/v1';

/** Name of the cookie holding the JWT. */
const TOKEN_COOKIE = 'token';

/** Options offered by the price filter on the index page. */
const PRICE_FILTERS = [10, 50, 100];

/* ------------------------------------------------------------------ *
 * Cookies
 * ------------------------------------------------------------------ */

/**
 * Read a cookie by name.
 *
 * @param {string} name Cookie name.
 * @returns {string|null} Its decoded value, or null when it is not set.
 */
function getCookie(name) {
    const prefix = `${encodeURIComponent(name)}=`;

    for (const part of document.cookie.split(';')) {
        const cookie = part.trim();
        if (cookie.startsWith(prefix)) {
            return decodeURIComponent(cookie.slice(prefix.length));
        }
    }
    return null;
}

/**
 * Store a cookie for the whole site.
 *
 * SameSite=Strict stops the browser sending it on cross-site requests, which
 * is the cheap defence against CSRF. It is deliberately *not* HttpOnly: the
 * project requires the script to read the token back, which is also why an
 * XSS bug here would hand the token over. Everything rendered from API data
 * goes through textContent for that reason.
 *
 * @param {string} name Cookie name.
 * @param {string} value Value to store.
 * @param {number} days How long to keep it.
 */
function setCookie(name, value, days = 1) {
    const expires = new Date(Date.now() + days * 864e5).toUTCString();
    const secure = window.location.protocol === 'https:' ? '; Secure' : '';

    document.cookie = `${encodeURIComponent(name)}=` +
        `${encodeURIComponent(value)}; expires=${expires}; path=/` +
        `; SameSite=Strict${secure}`;
}

/**
 * Remove a cookie by expiring it in the past.
 *
 * @param {string} name Cookie name.
 */
function deleteCookie(name) {
    document.cookie = `${encodeURIComponent(name)}=; expires=` +
        'Thu, 01 Jan 1970 00:00:00 GMT; path=/';
}

/* ------------------------------------------------------------------ *
 * Authentication
 * ------------------------------------------------------------------ */

/** @returns {string|null} The stored JWT, or null when signed out. */
function getToken() {
    return getCookie(TOKEN_COOKIE);
}

/** @returns {boolean} Whether a token is present. */
function isAuthenticated() {
    return Boolean(getToken());
}

/**
 * Show the login link only when signed out, and the log-out button only when
 * signed in. Called on every page.
 */
function updateNav() {
    const loginLink = document.getElementById('login-link');
    const logoutButton = document.getElementById('logout-button');
    const signedIn = isAuthenticated();

    if (loginLink) {
        loginLink.hidden = signedIn;
    }
    if (logoutButton) {
        logoutButton.hidden = !signedIn;
        logoutButton.addEventListener('click', () => {
            deleteCookie(TOKEN_COOKIE);
            window.location.href = 'index.html';
        });
    }
}

/* ------------------------------------------------------------------ *
 * API access
 * ------------------------------------------------------------------ */

/**
 * Call the API, attaching the token when there is one.
 *
 * @param {string} path Path below the API base, e.g. '/places/'.
 * @param {object} [options] Extra fetch options; `body` may be a plain object.
 * @returns {Promise<{ok: boolean, status: number, data: *}>} The parsed reply.
 */
async function apiFetch(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    const token = getToken();
    const config = { ...options, headers };

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }
    if (config.body && typeof config.body !== 'string') {
        headers['Content-Type'] = 'application/json';
        config.body = JSON.stringify(config.body);
    }

    const response = await fetch(`${API_BASE_URL}${path}`, config);

    // A 204 or an error page carries no JSON; do not let that throw.
    let data = null;
    try {
        data = await response.json();
    } catch (error) {
        data = null;
    }

    return { ok: response.ok, status: response.status, data };
}

/**
 * Pull a readable message out of an API error body.
 *
 * @param {*} data Parsed response body.
 * @param {string} fallback Message to use when the body says nothing useful.
 * @returns {string} A message fit to show the user.
 */
function errorMessage(data, fallback) {
    if (data && typeof data.error === 'string') {
        return data.error;
    }
    if (data && typeof data.message === 'string') {
        return data.message;
    }
    return fallback;
}

/* ------------------------------------------------------------------ *
 * Small DOM helpers
 * ------------------------------------------------------------------ */

/**
 * Read a query-string parameter from the current URL.
 *
 * @param {string} name Parameter name.
 * @returns {string|null} Its value, or null when absent.
 */
function getQueryParam(name) {
    return new URLSearchParams(window.location.search).get(name);
}

/**
 * Show a status or error message in an element.
 *
 * @param {HTMLElement|null} element Target element.
 * @param {string} text Message to show; an empty string clears it.
 * @param {string} [kind] 'error' or 'success'.
 */
function setMessage(element, text, kind = '') {
    if (!element) {
        return;
    }
    element.textContent = text;
    element.className = kind ? `message ${kind}` : 'message';
}

/**
 * Build an element. Text is set through textContent, never innerHTML, so
 * data coming back from the API cannot inject markup.
 *
 * @param {string} tag Tag name.
 * @param {object} [attributes] Attributes, plus optional `className`.
 * @param {string} [text] Text content.
 * @returns {HTMLElement} The new element.
 */
function createElement(tag, attributes = {}, text = '') {
    const element = document.createElement(tag);

    for (const [key, value] of Object.entries(attributes)) {
        if (key === 'className') {
            element.className = value;
        } else {
            element.setAttribute(key, value);
        }
    }
    if (text) {
        element.textContent = text;
    }
    return element;
}

/**
 * Render a rating as filled and empty stars.
 *
 * @param {number} rating Rating from 1 to 5.
 * @returns {string} e.g. '★★★★☆'.
 */
function stars(rating) {
    const score = Math.max(0, Math.min(5, Number(rating) || 0));
    return '★'.repeat(score) + '☆'.repeat(5 - score);
}

/**
 * Fill a <select> with options.
 *
 * @param {HTMLSelectElement|null} select The element to fill.
 * @param {Array<{value: string, label: string}>} options Options to add.
 */
function fillSelect(select, options) {
    if (!select) {
        return;
    }
    select.replaceChildren();
    for (const { value, label } of options) {
        select.append(createElement('option', { value }, label));
    }
}

/**
 * Pick an illustrative icon for an amenity, by keyword.
 *
 * @param {string} name Amenity name.
 * @returns {string|null} Path to an icon, or null when none fits.
 */
function amenityIcon(name) {
    const label = String(name).toLowerCase();

    if (label.includes('wifi') || label.includes('wi-fi') ||
        label.includes('internet')) {
        return 'images/icon_wifi.png';
    }
    if (label.includes('bath') || label.includes('pool') ||
        label.includes('shower') || label.includes('spa')) {
        return 'images/icon_bath.png';
    }
    if (label.includes('bed') || label.includes('room') ||
        label.includes('linen')) {
        return 'images/icon_bed.png';
    }
    return null;
}

/* ------------------------------------------------------------------ *
 * Login page
 * ------------------------------------------------------------------ */

/**
 * Wire up the login form: POST the credentials, store the token, move on.
 */
function initLoginPage() {
    const form = document.getElementById('login-form');
    const message = document.getElementById('login-message');

    if (!form) {
        return;
    }

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        setMessage(message, 'Signing in…');

        const email = document.getElementById('email').value;
        const password = document.getElementById('password').value;

        let result;
        try {
            result = await apiFetch('/auth/login', {
                method: 'POST',
                body: { email, password }
            });
        } catch (error) {
            setMessage(message,
                'Could not reach the API. Is it running?', 'error');
            return;
        }

        if (!result.ok) {
            setMessage(message,
                errorMessage(result.data, 'Login failed'), 'error');
            return;
        }

        setCookie(TOKEN_COOKIE, result.data.access_token);
        window.location.href = 'index.html';
    });
}

/* ------------------------------------------------------------------ *
 * Index page — list of places
 * ------------------------------------------------------------------ */

/** Places currently loaded, kept so filtering needs no second request. */
let loadedPlaces = [];

/**
 * Build one place card.
 *
 * @param {object} place A place as returned by GET /places/.
 * @returns {HTMLElement} The card element.
 */
function buildPlaceCard(place) {
    const card = createElement('article', { className: 'place-card' });

    card.dataset.price = place.price;
    card.append(createElement('div', { className: 'place-card-banner' }));

    const body = createElement('div', { className: 'place-card-body' });
    body.append(createElement('h2', { className: 'place-name' }, place.title));
    body.append(createElement('p', { className: 'place-price' },
        `$${Number(place.price).toFixed(2)} per night`));

    const link = createElement('a', {
        className: 'details-button',
        href: `place.html?id=${encodeURIComponent(place.id)}`
    }, 'View Details');
    body.append(link);

    card.append(body);
    return card;
}

/**
 * Replace the contents of #places-list with the given places.
 *
 * @param {Array<object>} places Places to show.
 */
function displayPlaces(places) {
    const list = document.getElementById('places-list');

    if (!list) {
        return;
    }
    list.replaceChildren();
    for (const place of places) {
        list.append(buildPlaceCard(place));
    }
}

/**
 * Show only the places at or below the selected price.
 *
 * Filtering is done by toggling `display` on cards already in the DOM, so no
 * request is made and the page never reloads.
 *
 * @param {string} selected The chosen value: a number, or 'all'.
 */
function applyPriceFilter(selected) {
    const cards = document.querySelectorAll('#places-list .place-card');
    const limit = selected === 'all' ? Infinity : Number(selected);
    let shown = 0;

    for (const card of cards) {
        const visible = Number(card.dataset.price) <= limit;
        card.style.display = visible ? '' : 'none';
        shown += visible ? 1 : 0;
    }

    const message = document.getElementById('places-message');
    if (loadedPlaces.length && !shown) {
        setMessage(message, 'No places match that price.');
    } else {
        setMessage(message, '');
    }
}

/**
 * Fetch every place and render it.
 *
 * The endpoint is public, so this runs whether or not anyone is signed in;
 * `apiFetch` still attaches the token when there is one.
 */
async function fetchPlaces() {
    const message = document.getElementById('places-message');
    setMessage(message, 'Loading places…');

    let result;
    try {
        result = await apiFetch('/places/');
    } catch (error) {
        setMessage(message,
            'Could not reach the API. Is it running?', 'error');
        return;
    }

    if (!result.ok) {
        setMessage(message,
            errorMessage(result.data, 'Could not load places'), 'error');
        return;
    }

    loadedPlaces = result.data;
    displayPlaces(loadedPlaces);

    if (!loadedPlaces.length) {
        setMessage(message, 'No places have been listed yet.');
    } else {
        setMessage(message, '');
    }
}

/** Set up the index page: fill the filter, load places, wire the filter. */
function initIndexPage() {
    const filter = document.getElementById('price-filter');

    fillSelect(filter, [
        ...PRICE_FILTERS.map((price) => ({
            value: String(price), label: `$${price}`
        })),
        { value: 'all', label: 'All' }
    ]);
    if (filter) {
        filter.value = 'all';
        filter.addEventListener('change', (event) => {
            applyPriceFilter(event.target.value);
        });
    }

    fetchPlaces();
}

/* ------------------------------------------------------------------ *
 * Place page — details and reviews
 * ------------------------------------------------------------------ */

/**
 * Fetch users once and map their ids to display names.
 *
 * Reviews carry only `user_id`, so the author's name has to be joined on the
 * client. A failure here is not fatal — reviews just show a generic author.
 *
 * @returns {Promise<Map<string, string>>} id → "First Last".
 */
async function fetchUserNames() {
    const names = new Map();

    try {
        const result = await apiFetch('/users/');
        if (result.ok && Array.isArray(result.data)) {
            for (const user of result.data) {
                names.set(user.id,
                    `${user.first_name} ${user.last_name}`.trim());
            }
        }
    } catch (error) {
        // Leave the map empty; the caller falls back to a generic label.
    }
    return names;
}

/**
 * Render the details of one place into #place-details.
 *
 * @param {object} place A place as returned by GET /places/<id>.
 */
function displayPlaceDetails(place) {
    const container = document.getElementById('place-details');
    const heading = document.getElementById('place-title');

    if (heading) {
        heading.textContent = place.title;
        document.title = `HBnB — ${place.title}`;
    }
    if (!container) {
        return;
    }
    container.replaceChildren();

    const info = createElement('div', { className: 'place-info' });
    const host = place.owner
        ? `${place.owner.first_name} ${place.owner.last_name}`.trim()
        : 'Unknown';

    info.append(createElement('p', { className: 'place-host' },
        `Host: ${host}`));
    info.append(createElement('p', { className: 'place-price' },
        `Price: $${Number(place.price).toFixed(2)} per night`));
    info.append(createElement('p', { className: 'place-description' },
        place.description || 'No description provided.'));

    info.append(createElement('h2', {}, 'Amenities'));
    const amenities = place.amenities || [];

    if (!amenities.length) {
        info.append(createElement('p', { className: 'muted' },
            'No amenities listed.'));
    } else {
        const list = createElement('ul', { className: 'amenity-list' });
        for (const amenity of amenities) {
            const item = createElement('li', { className: 'amenity' });
            const icon = amenityIcon(amenity.name);

            if (icon) {
                item.append(createElement('img', {
                    src: icon, alt: '', className: 'amenity-icon'
                }));
            }
            item.append(createElement('span', {}, amenity.name));
            list.append(item);
        }
        info.append(list);
    }

    container.append(info);
}

/**
 * Render the reviews of a place into #reviews-list.
 *
 * @param {Array<object>} reviews Reviews attached to the place.
 * @param {Map<string, string>} userNames id → display name.
 */
function displayReviews(reviews, userNames) {
    const list = document.getElementById('reviews-list');

    if (!list) {
        return;
    }
    list.replaceChildren();

    if (!reviews.length) {
        list.append(createElement('p', { className: 'muted' },
            'No reviews yet. Be the first to write one.'));
        return;
    }

    for (const review of reviews) {
        const card = createElement('article', { className: 'review-card' });

        card.append(createElement('p', { className: 'review-author' },
            userNames.get(review.user_id) || 'A guest'));
        card.append(createElement('p', { className: 'review-rating' },
            stars(review.rating)));
        card.append(createElement('p', { className: 'review-comment' },
            review.text));
        list.append(card);
    }
}

/**
 * Fetch one place and render it, along with its reviews.
 *
 * @param {string} placeId Id of the place to show.
 */
async function fetchPlaceDetails(placeId) {
    const message = document.getElementById('place-message');
    setMessage(message, 'Loading place…');

    let result;
    try {
        result = await apiFetch(`/places/${encodeURIComponent(placeId)}`);
    } catch (error) {
        setMessage(message,
            'Could not reach the API. Is it running?', 'error');
        return;
    }

    if (result.status === 404) {
        setMessage(message, 'That place does not exist.', 'error');
        return;
    }
    if (!result.ok) {
        setMessage(message,
            errorMessage(result.data, 'Could not load this place'), 'error');
        return;
    }

    setMessage(message, '');
    displayPlaceDetails(result.data);
    displayReviews(result.data.reviews || [], await fetchUserNames());
}

/**
 * Submit the inline review form on the place page.
 *
 * @param {string} placeId Place being reviewed.
 */
function initInlineReviewForm(placeId) {
    const form = document.getElementById('review-form');
    const message = document.getElementById('review-message');

    if (!form) {
        return;
    }

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        setMessage(message, 'Sending…');

        const result = await submitReview(
            placeId,
            document.getElementById('review-text').value,
            document.getElementById('rating').value
        );

        if (!result.ok) {
            setMessage(message,
                errorMessage(result.data, 'Failed to submit review'), 'error');
            return;
        }

        setMessage(message, 'Review submitted.', 'success');
        form.reset();
        fetchPlaceDetails(placeId);
    });
}

/** Set up the place page. */
function initPlacePage() {
    const placeId = getPlaceIdFromURL();
    const addReview = document.getElementById('add-review');
    const loginPrompt = document.getElementById('login-prompt');

    if (!placeId) {
        setMessage(document.getElementById('place-message'),
            'No place was specified.', 'error');
        return;
    }

    // The add-review form is only shown to signed-in visitors; everyone else
    // gets a prompt to log in. The API enforces this too — this is only so
    // the page does not offer something that would be refused.
    const signedIn = isAuthenticated();
    if (addReview) {
        addReview.hidden = !signedIn;
    }
    if (loginPrompt) {
        loginPrompt.hidden = signedIn;
    }
    if (signedIn) {
        initInlineReviewForm(placeId);
    }

    fetchPlaceDetails(placeId);
}

/* ------------------------------------------------------------------ *
 * Add-review page
 * ------------------------------------------------------------------ */

/**
 * Read the place id from the query string.
 *
 * @returns {string|null} The id, or null when it is missing.
 */
function getPlaceIdFromURL() {
    return getQueryParam('id');
}

/**
 * POST a review to the API.
 *
 * @param {string} placeId Place being reviewed.
 * @param {string} text The review body.
 * @param {string|number} rating Rating from 1 to 5.
 * @returns {Promise<{ok: boolean, status: number, data: *}>} The reply.
 */
async function submitReview(placeId, text, rating) {
    try {
        return await apiFetch('/reviews/', {
            method: 'POST',
            body: {
                text,
                rating: Number(rating),
                place_id: placeId
            }
        });
    } catch (error) {
        return {
            ok: false,
            status: 0,
            data: { error: 'Could not reach the API. Is it running?' }
        };
    }
}

/**
 * Set up the standalone add-review page.
 *
 * Unauthenticated visitors are sent back to the index page, as required.
 */
function initAddReviewPage() {
    const token = getToken();

    if (!token) {
        window.location.href = 'index.html';
        return;
    }

    const placeId = getPlaceIdFromURL();
    const form = document.getElementById('review-form');
    const message = document.getElementById('review-message');
    const backLink = document.getElementById('place-back-link');

    if (!placeId) {
        setMessage(message, 'No place was specified.', 'error');
        if (form) {
            form.querySelector('button[type="submit"]').disabled = true;
        }
        return;
    }

    if (backLink) {
        backLink.href = `place.html?id=${encodeURIComponent(placeId)}`;
        backLink.textContent = 'Back to this place';
    }
    showReviewedPlaceName(placeId);

    if (!form) {
        return;
    }

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        setMessage(message, 'Sending…');

        const result = await submitReview(
            placeId,
            document.getElementById('review').value,
            document.getElementById('rating').value
        );

        if (!result.ok) {
            setMessage(message,
                errorMessage(result.data, 'Failed to submit review'), 'error');
            return;
        }

        setMessage(message, 'Review submitted successfully.', 'success');
        form.reset();
    });
}

/**
 * Name the place being reviewed, so the form is not anonymous.
 *
 * @param {string} placeId Place being reviewed.
 */
async function showReviewedPlaceName(placeId) {
    const context = document.getElementById('reviewing-place');

    if (!context) {
        return;
    }

    try {
        const result = await apiFetch(`/places/${encodeURIComponent(placeId)}`);
        if (result.ok && result.data && result.data.title) {
            const label = createElement('strong', {}, result.data.title);
            context.prepend(document.createTextNode('Reviewing '), label,
                document.createTextNode(' · '));
        }
    } catch (error) {
        // Leave the heading as it is; the form still works.
    }
}

/* ------------------------------------------------------------------ *
 * Dispatch
 * ------------------------------------------------------------------ */

document.addEventListener('DOMContentLoaded', () => {
    updateNav();

    switch (document.body.dataset.page) {
        case 'login':
            initLoginPage();
            break;
        case 'index':
            initIndexPage();
            break;
        case 'place':
            initPlacePage();
            break;
        case 'add-review':
            initAddReviewPage();
            break;
        default:
            break;
    }
});
