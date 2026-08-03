#!/usr/bin/env bash
#
# Black-box tests of the HBnB v1 API, driven with cURL.
#
# Start the application and seed the administrator first:
#     python run.py
#     sqlite3 instance/development.db < sql/seed.sql   # once
# then, from the part3/ directory:
#     ./tests/api_curl_tests.sh
#
# Every check prints the observed status code next to the expected one. The
# script exits non-zero if any check fails.

set -u

BASE_URL="${BASE_URL:-http://127.0.0.1:5000/api/v1}"
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@hbnb.io}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin1234}"
PASSED=0
FAILED=0
BODY=''

# check <description> <expected> <method> <path> [payload] [token]
check() {
    local description="$1" expected="$2" method="$3" path="$4"
    local payload="${5:-}" token="${6:-}"
    local response status
    local -a args=(-s -w '\n%{http_code}' -X "$method" "$BASE_URL$path")

    [ -n "$token" ] && args+=(-H "Authorization: Bearer $token")
    [ -n "$payload" ] && args+=(-H 'Content-Type: application/json'
                                -d "$payload")

    response=$(curl "${args[@]}")
    status="${response##*$'\n'}"
    BODY="${response%$'\n'*}"

    if [ "$status" = "$expected" ]; then
        PASSED=$((PASSED + 1))
        printf 'ok    %-3s  %-6s %-34s %s\n' \
            "$status" "$method" "${path:0:34}" "$description"
    else
        FAILED=$((FAILED + 1))
        printf 'FAIL  %-3s  %-6s %-34s %s (expected %s)\n        %s\n' \
            "$status" "$method" "${path:0:34}" "$description" "$expected" \
            "$BODY"
    fi
}

json_field() {
    printf '%s' "$BODY" | python3 -c \
        "import json, sys; print(json.load(sys.stdin).get('$1', ''))"
}

# The in-file database survives restarts, so suffix the identities this run
# creates and keep repeated runs independent.
RUN=$$

echo '--- Authentication ----------------------------------------------'

check 'the seeded administrator can log in' 200 POST /auth/login \
    "{\"email\": \"$ADMIN_EMAIL\", \"password\": \"$ADMIN_PASSWORD\"}"
ADMIN_TOKEN=$(json_field access_token)

if [ -z "$ADMIN_TOKEN" ]; then
    echo
    echo "Could not log in as $ADMIN_EMAIL — seed the administrator first:"
    echo '    sqlite3 instance/development.db < sql/seed.sql'
    exit 1
fi

check 'a wrong password is refused' 401 POST /auth/login \
    "{\"email\": \"$ADMIN_EMAIL\", \"password\": \"wrong-password\"}"
check 'an unknown email is refused' 401 POST /auth/login \
    '{"email": "nobody@example.com", "password": "whatever"}'
check 'the protected endpoint accepts a token' 200 GET /protected '' \
    "$ADMIN_TOKEN"
check 'the protected endpoint refuses an anonymous caller' 401 GET /protected

echo
echo '--- Users -------------------------------------------------------'

check 'an admin registers a user' 201 POST /users/ \
    "{\"first_name\": \"John\", \"last_name\": \"Doe\",
      \"email\": \"john.$RUN@example.com\", \"password\": \"password123\"}" \
    "$ADMIN_TOKEN"
USER_ID=$(json_field id)

check 'the new user can log in' 200 POST /auth/login \
    "{\"email\": \"john.$RUN@example.com\", \"password\": \"password123\"}"
USER_TOKEN=$(json_field access_token)

check 'an admin registers a second user' 201 POST /users/ \
    "{\"first_name\": \"Alice\", \"last_name\": \"Smith\",
      \"email\": \"alice.$RUN@example.com\", \"password\": \"password123\"}" \
    "$ADMIN_TOKEN"
OTHER_ID=$(json_field id)

check 'the second user logs in' 200 POST /auth/login \
    "{\"email\": \"alice.$RUN@example.com\", \"password\": \"password123\"}"
OTHER_TOKEN=$(json_field access_token)

check 'a regular user may not register anyone' 403 POST /users/ \
    "{\"first_name\": \"Mallory\", \"last_name\": \"X\",
      \"email\": \"mallory.$RUN@example.com\", \"password\": \"password123\"}" \
    "$USER_TOKEN"
check 'an anonymous caller may not register anyone' 401 POST /users/ \
    "{\"first_name\": \"Mallory\", \"last_name\": \"X\",
      \"email\": \"m2.$RUN@example.com\", \"password\": \"password123\"}"
check 'a duplicate email is refused' 400 POST /users/ \
    "{\"first_name\": \"Twin\", \"last_name\": \"Doe\",
      \"email\": \"john.$RUN@example.com\", \"password\": \"password123\"}" \
    "$ADMIN_TOKEN"
check 'invalid data is refused' 400 POST /users/ \
    '{"first_name": "", "last_name": "", "email": "invalid-email",
      "password": "password123"}' "$ADMIN_TOKEN"

check 'listing users is public' 200 GET /users/
check 'reading a user is public' 200 GET "/users/$USER_ID"
check 'an unknown user is reported' 404 GET /users/does-not-exist

check 'a user edits their own name' 200 PUT "/users/$USER_ID" \
    '{"first_name": "Jane"}' "$USER_TOKEN"
check 'a user may not edit their own email' 400 PUT "/users/$USER_ID" \
    "{\"email\": \"new.$RUN@example.com\"}" "$USER_TOKEN"
check 'a user may not edit their own password' 400 PUT "/users/$USER_ID" \
    '{"password": "new-password"}' "$USER_TOKEN"
check 'a user may not edit someone else' 403 PUT "/users/$OTHER_ID" \
    '{"first_name": "Hacked"}' "$USER_TOKEN"
check 'an admin may edit anyone email included' 200 PUT "/users/$OTHER_ID" \
    "{\"email\": \"alice.moved.$RUN@example.com\"}" "$ADMIN_TOKEN"
check 'an admin may not create a duplicate email' 400 PUT "/users/$OTHER_ID" \
    "{\"email\": \"john.$RUN@example.com\"}" "$ADMIN_TOKEN"

echo
echo '--- Amenities ---------------------------------------------------'

check 'an admin creates an amenity' 201 POST /amenities/ \
    "{\"name\": \"Wi-Fi $RUN\"}" "$ADMIN_TOKEN"
WIFI_ID=$(json_field id)

check 'an admin creates a second amenity' 201 POST /amenities/ \
    "{\"name\": \"Parking $RUN\"}" "$ADMIN_TOKEN"
PARKING_ID=$(json_field id)

check 'a regular user may not create one' 403 POST /amenities/ \
    "{\"name\": \"Sauna $RUN\"}" "$USER_TOKEN"
check 'an anonymous caller may not create one' 401 POST /amenities/ \
    "{\"name\": \"Sauna $RUN\"}"
check 'a duplicate name is refused' 400 POST /amenities/ \
    "{\"name\": \"Wi-Fi $RUN\"}" "$ADMIN_TOKEN"
check 'an empty name is refused' 400 POST /amenities/ '{"name": ""}' \
    "$ADMIN_TOKEN"

check 'listing amenities is public' 200 GET /amenities/
check 'reading an amenity is public' 200 GET "/amenities/$WIFI_ID"
check 'an unknown amenity is reported' 404 GET /amenities/does-not-exist
check 'an admin updates an amenity' 200 PUT "/amenities/$WIFI_ID" \
    "{\"name\": \"Wi-Fi fast $RUN\"}" "$ADMIN_TOKEN"
check 'a regular user may not update one' 403 PUT "/amenities/$WIFI_ID" \
    '{"name": "Hacked"}' "$USER_TOKEN"

echo
echo '--- Places ------------------------------------------------------'

check 'a signed-in user creates a place' 201 POST /places/ \
    "{\"title\": \"Cozy Apartment\", \"description\": \"A nice place\",
      \"price\": 100.0, \"latitude\": 37.7749, \"longitude\": -122.4194,
      \"amenities\": [\"$WIFI_ID\"]}" "$USER_TOKEN"
PLACE_ID=$(json_field id)

check 'the owner recorded is the token holder' 200 GET "/places/$PLACE_ID"
check 'an anonymous caller may not create a place' 401 POST /places/ \
    '{"title": "X", "price": 10.0, "latitude": 1.0, "longitude": 1.0}'
check 'missing fields are refused' 400 POST /places/ '{"title": "X"}' \
    "$USER_TOKEN"
check 'a negative price is refused' 400 POST /places/ \
    '{"title": "X", "price": -50.0, "latitude": 1.0, "longitude": 1.0}' \
    "$USER_TOKEN"
check 'a latitude above 90 is refused' 400 POST /places/ \
    '{"title": "X", "price": 50.0, "latitude": 91.0, "longitude": 1.0}' \
    "$USER_TOKEN"
check 'an unknown amenity is refused' 400 POST /places/ \
    '{"title": "X", "price": 50.0, "latitude": 1.0, "longitude": 1.0,
      "amenities": ["does-not-exist"]}' "$USER_TOKEN"

check 'listing places is public' 200 GET /places/
check 'reading a place is public' 200 GET "/places/$PLACE_ID"
check 'an unknown place is reported' 404 GET /places/does-not-exist

check 'the owner updates their place' 200 PUT "/places/$PLACE_ID" \
    '{"title": "Luxury Condo", "price": 200.0}' "$USER_TOKEN"
check 'a stranger may not update it' 403 PUT "/places/$PLACE_ID" \
    '{"title": "Hacked"}' "$OTHER_TOKEN"
check 'an anonymous caller may not update it' 401 PUT "/places/$PLACE_ID" \
    '{"title": "Hacked"}'
check 'an admin may update any place' 200 PUT "/places/$PLACE_ID" \
    '{"title": "Moderated Title"}' "$ADMIN_TOKEN"
check 'the amenities can be replaced' 200 PUT "/places/$PLACE_ID" \
    "{\"amenities\": [\"$PARKING_ID\"]}" "$USER_TOKEN"
check 'an out-of-range update is refused' 400 PUT "/places/$PLACE_ID" \
    '{"latitude": 200.0}' "$USER_TOKEN"

echo
echo '--- Reviews -----------------------------------------------------'

check 'a visitor reviews the place' 201 POST /reviews/ \
    "{\"text\": \"Great place to stay!\", \"rating\": 5,
      \"place_id\": \"$PLACE_ID\"}" "$OTHER_TOKEN"
REVIEW_ID=$(json_field id)

check 'the owner may not review their own place' 400 POST /reviews/ \
    "{\"text\": \"Mine is lovely\", \"rating\": 5,
      \"place_id\": \"$PLACE_ID\"}" "$USER_TOKEN"
check 'the same visitor may not review it twice' 400 POST /reviews/ \
    "{\"text\": \"On reflection\", \"rating\": 3,
      \"place_id\": \"$PLACE_ID\"}" "$OTHER_TOKEN"
check 'an anonymous caller may not review' 401 POST /reviews/ \
    "{\"text\": \"Anonymous\", \"rating\": 5, \"place_id\": \"$PLACE_ID\"}"
check 'an unknown place is refused' 400 POST /reviews/ \
    '{"text": "Ghost", "rating": 5, "place_id": "does-not-exist"}' \
    "$OTHER_TOKEN"
check 'a rating above 5 is refused' 400 POST /reviews/ \
    "{\"text\": \"Too good\", \"rating\": 6, \"place_id\": \"$PLACE_ID\"}" \
    "$OTHER_TOKEN"
check 'empty text is refused' 400 POST /reviews/ \
    "{\"text\": \"   \", \"rating\": 5, \"place_id\": \"$PLACE_ID\"}" \
    "$OTHER_TOKEN"

check 'listing reviews is public' 200 GET /reviews/
check 'reading a review is public' 200 GET "/reviews/$REVIEW_ID"
check 'an unknown review is reported' 404 GET /reviews/does-not-exist
check 'the reviews of a place are public' 200 GET "/places/$PLACE_ID/reviews"
check 'reviews of an unknown place are reported' 404 GET \
    /places/does-not-exist/reviews

check 'the author updates their review' 200 PUT "/reviews/$REVIEW_ID" \
    '{"text": "Amazing stay!", "rating": 4}' "$OTHER_TOKEN"
check 'a stranger may not update it' 403 PUT "/reviews/$REVIEW_ID" \
    '{"text": "Hacked"}' "$USER_TOKEN"
check 'an admin may update any review' 200 PUT "/reviews/$REVIEW_ID" \
    '{"text": "Moderated text"}' "$ADMIN_TOKEN"
check 'a stranger may not delete it' 403 DELETE "/reviews/$REVIEW_ID" '' \
    "$USER_TOKEN"
check 'the author deletes their review' 200 DELETE "/reviews/$REVIEW_ID" '' \
    "$OTHER_TOKEN"
check 'the review is gone' 404 GET "/reviews/$REVIEW_ID"
check 'deleting an unknown review is reported' 404 DELETE \
    /reviews/does-not-exist '' "$OTHER_TOKEN"

echo
echo "-----------------------------------------------------------------"
echo "passed: $PASSED   failed: $FAILED"
[ "$FAILED" -eq 0 ]
