#!/usr/bin/env bash
#
# Black-box tests of the HBnB v1 API, driven with cURL.
#
# Start the application first:
#     python run.py
# then, from the part2/ directory:
#     ./tests/api_curl_tests.sh
#
# Every check prints the observed status code next to the expected one. The
# script exits non-zero as soon as any check fails, so it can be used as a
# smoke test after a change.

set -u

BASE_URL="${BASE_URL:-http://127.0.0.1:5000/api/v1}"
PASSED=0
FAILED=0
BODY=''

# check <description> <expected status> <method> <path> [json payload]
check() {
    local description="$1" expected="$2" method="$3" path="$4" payload="${5:-}"
    local response status

    if [ -n "$payload" ]; then
        response=$(curl -s -w '\n%{http_code}' -X "$method" "$BASE_URL$path" \
            -H 'Content-Type: application/json' -d "$payload")
    else
        response=$(curl -s -w '\n%{http_code}' -X "$method" "$BASE_URL$path")
    fi

    status="${response##*$'\n'}"
    BODY="${response%$'\n'*}"

    if [ "$status" = "$expected" ]; then
        PASSED=$((PASSED + 1))
        printf 'ok    %-3s  %-6s %-32s %s\n' \
            "$status" "$method" "$path" "$description"
    else
        FAILED=$((FAILED + 1))
        printf 'FAIL  %-3s  %-6s %-32s %s (expected %s)\n        %s\n' \
            "$status" "$method" "$path" "$description" "$expected" "$BODY"
    fi
}

# Read one field out of the body of the last response.
json_field() {
    printf '%s' "$BODY" | python3 -c \
        "import json, sys; print(json.load(sys.stdin).get('$1', ''))"
}

# A run leaves objects behind in the in-memory store, so emails and titles are
# suffixed to keep repeated runs against the same server independent.
RUN=$$

echo '--- Users -------------------------------------------------------'

check 'create a user' 201 POST /users/ \
    "{\"first_name\": \"John\", \"last_name\": \"Doe\",
      \"email\": \"john.doe.$RUN@example.com\"}"
USER_ID=$(json_field id)

check 'reject an empty name and a malformed email' 400 POST /users/ \
    '{"first_name": "", "last_name": "", "email": "invalid-email"}'

check 'reject a duplicate email' 400 POST /users/ \
    "{\"first_name\": \"Jane\", \"last_name\": \"Doe\",
      \"email\": \"john.doe.$RUN@example.com\"}"

check 'reject a missing field' 400 POST /users/ \
    '{"first_name": "John", "email": "missing.last.name@example.com"}'

check 'reject a first name over 50 characters' 400 POST /users/ \
    '{"first_name": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "last_name": "Doe", "email": "too.long@example.com"}'

check 'list the users' 200 GET /users/
check 'retrieve the user by id' 200 GET "/users/$USER_ID"
check 'report an unknown user' 404 GET /users/does-not-exist

check 'update the user' 200 PUT "/users/$USER_ID" \
    "{\"first_name\": \"Jane\", \"last_name\": \"Doe\",
      \"email\": \"jane.doe.$RUN@example.com\"}"

check 'reject an invalid update' 400 PUT "/users/$USER_ID" \
    '{"first_name": ""}'

check 'report an unknown user on update' 404 PUT /users/does-not-exist \
    '{"first_name": "Jane"}'

echo
echo '--- Amenities ---------------------------------------------------'

check 'create an amenity' 201 POST /amenities/ '{"name": "Wi-Fi"}'
WIFI_ID=$(json_field id)

check 'create a second amenity' 201 POST /amenities/ '{"name": "Parking"}'
PARKING_ID=$(json_field id)

check 'reject an empty name' 400 POST /amenities/ '{"name": ""}'
check 'reject a missing name' 400 POST /amenities/ '{}'

check 'list the amenities' 200 GET /amenities/
check 'retrieve the amenity by id' 200 GET "/amenities/$WIFI_ID"
check 'report an unknown amenity' 404 GET /amenities/does-not-exist

check 'update the amenity' 200 PUT "/amenities/$WIFI_ID" \
    '{"name": "Air Conditioning"}'
check 'reject an invalid update' 400 PUT "/amenities/$WIFI_ID" '{"name": ""}'
check 'report an unknown amenity on update' 404 PUT \
    /amenities/does-not-exist '{"name": "Wi-Fi"}'

echo
echo '--- Places ------------------------------------------------------'

check 'create a place' 201 POST /places/ \
    "{\"title\": \"Cozy Apartment\", \"description\": \"A nice place to stay\",
      \"price\": 100.0, \"latitude\": 37.7749, \"longitude\": -122.4194,
      \"owner_id\": \"$USER_ID\", \"amenities\": [\"$WIFI_ID\"]}"
PLACE_ID=$(json_field id)

check 'reject an unknown owner' 400 POST /places/ \
    '{"title": "Cozy Apartment", "price": 100.0, "latitude": 37.7749,
      "longitude": -122.4194, "owner_id": "does-not-exist"}'

check 'reject an unknown amenity' 400 POST /places/ \
    "{\"title\": \"Cozy Apartment\", \"price\": 100.0, \"latitude\": 37.7749,
      \"longitude\": -122.4194, \"owner_id\": \"$USER_ID\",
      \"amenities\": [\"does-not-exist\"]}"

check 'reject missing required fields' 400 POST /places/ \
    '{"title": "Cozy Apartment"}'

check 'reject a negative price' 400 POST /places/ \
    "{\"title\": \"Cozy Apartment\", \"price\": -50.0, \"latitude\": 37.7749,
      \"longitude\": -122.4194, \"owner_id\": \"$USER_ID\"}"

check 'reject a latitude above 90' 400 POST /places/ \
    "{\"title\": \"Cozy Apartment\", \"price\": 100.0, \"latitude\": 91.0,
      \"longitude\": -122.4194, \"owner_id\": \"$USER_ID\"}"

check 'reject a longitude below -180' 400 POST /places/ \
    "{\"title\": \"Cozy Apartment\", \"price\": 100.0, \"latitude\": 37.7749,
      \"longitude\": -181.0, \"owner_id\": \"$USER_ID\"}"

check 'accept the coordinate boundaries' 201 POST /places/ \
    "{\"title\": \"Edge Cabin\", \"price\": 1.0, \"latitude\": 90.0,
      \"longitude\": -180.0, \"owner_id\": \"$USER_ID\"}"

check 'list the places' 200 GET /places/
check 'retrieve the place with owner and amenities' 200 GET "/places/$PLACE_ID"
check 'report an unknown place' 404 GET /places/does-not-exist

check 'update the place' 200 PUT "/places/$PLACE_ID" \
    '{"title": "Luxury Condo", "description": "An upscale place to stay",
      "price": 200.0}'

check 'replace the amenities of the place' 200 PUT "/places/$PLACE_ID" \
    "{\"amenities\": [\"$PARKING_ID\"]}"

check 'reject an out-of-range update' 400 PUT "/places/$PLACE_ID" \
    '{"latitude": 200.0}'

check 'report an unknown place on update' 404 PUT /places/does-not-exist \
    '{"title": "Luxury Condo"}'

echo
echo '--- Reviews -----------------------------------------------------'

check 'create the review author' 201 POST /users/ \
    "{\"first_name\": \"Alice\", \"last_name\": \"Smith\",
      \"email\": \"alice.$RUN@example.com\"}"
REVIEWER_ID=$(json_field id)

check 'create a review' 201 POST /reviews/ \
    "{\"text\": \"Great place to stay!\", \"rating\": 5,
      \"user_id\": \"$REVIEWER_ID\", \"place_id\": \"$PLACE_ID\"}"
REVIEW_ID=$(json_field id)

check 'reject an unknown user' 400 POST /reviews/ \
    "{\"text\": \"Great place to stay!\", \"rating\": 5,
      \"user_id\": \"does-not-exist\", \"place_id\": \"$PLACE_ID\"}"

check 'reject an unknown place' 400 POST /reviews/ \
    "{\"text\": \"Great place to stay!\", \"rating\": 5,
      \"user_id\": \"$REVIEWER_ID\", \"place_id\": \"does-not-exist\"}"

check 'reject an empty text' 400 POST /reviews/ \
    "{\"text\": \"   \", \"rating\": 5,
      \"user_id\": \"$REVIEWER_ID\", \"place_id\": \"$PLACE_ID\"}"

check 'reject a rating above 5' 400 POST /reviews/ \
    "{\"text\": \"Great place to stay!\", \"rating\": 6,
      \"user_id\": \"$REVIEWER_ID\", \"place_id\": \"$PLACE_ID\"}"

check 'reject a rating below 1' 400 POST /reviews/ \
    "{\"text\": \"Great place to stay!\", \"rating\": 0,
      \"user_id\": \"$REVIEWER_ID\", \"place_id\": \"$PLACE_ID\"}"

check 'reject missing required fields' 400 POST /reviews/ \
    '{"text": "Great place to stay!"}'

check 'list the reviews' 200 GET /reviews/
check 'retrieve the review by id' 200 GET "/reviews/$REVIEW_ID"
check 'report an unknown review' 404 GET /reviews/does-not-exist
check 'list the reviews of the place' 200 GET "/places/$PLACE_ID/reviews"
check 'report an unknown place' 404 GET /places/does-not-exist/reviews

check 'update the review' 200 PUT "/reviews/$REVIEW_ID" \
    '{"text": "Amazing stay!", "rating": 4}'
check 'reject an out-of-range rating' 400 PUT "/reviews/$REVIEW_ID" \
    '{"rating": 10}'
check 'report an unknown review on update' 404 PUT /reviews/does-not-exist \
    '{"text": "Amazing stay!"}'

check 'delete the review' 200 DELETE "/reviews/$REVIEW_ID"
check 'report the review as gone' 404 GET "/reviews/$REVIEW_ID"
check 'report an unknown review on delete' 404 DELETE /reviews/does-not-exist

echo
echo "-----------------------------------------------------------------"
echo "passed: $PASSED   failed: $FAILED"
[ "$FAILED" -eq 0 ]
