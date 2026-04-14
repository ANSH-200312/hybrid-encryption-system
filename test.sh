#!/bin/bash
# =============================================================================
# test.sh — Automated API tests using curl
# =============================================================================
# Usage:
#   chmod +x test.sh
#   ./test.sh
#
# Requires: curl, jq
# The app must be running: docker-compose up
# =============================================================================

BASE="http://localhost:5000"
PASS=0
FAIL=0
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

pass() { echo -e "${GREEN}  ✓ PASS${NC} — $1"; ((PASS++)); }
fail() { echo -e "${RED}  ✗ FAIL${NC} — $1"; ((FAIL++)); }
info() { echo -e "${YELLOW}▶ $1${NC}"; }

# ── Create a small test JPEG (1x1 pixel) ─────────────────────────────────────
# Minimal valid JPEG bytes
TEST_IMAGE=$(mktemp --suffix=.jpg)
printf '\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c $.\' ",#\x1c\x1c(7),01444\x1f'\''9=82<.342\x1eC  2!!22222222222222222222222222222222222222222222222222\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00\xff\xc4\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xf5\x0a\x28\xa2\x80\xff\xd9' > "$TEST_IMAGE"

# ── Test 1: Health check ──────────────────────────────────────────────────────
info "Test 1: Health check"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE/api/images/health")
[ "$STATUS" = "200" ] && pass "Health check returns 200" || fail "Health check failed (got $STATUS)"

# ── Test 2: Login as admin ────────────────────────────────────────────────────
info "Test 2: Admin login"
RESP=$(curl -s -X POST "$BASE/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@1234"}')
ADMIN_TOKEN=$(echo "$RESP" | jq -r '.token // empty')
ROLE=$(echo "$RESP" | jq -r '.role // empty')

if [ -n "$ADMIN_TOKEN" ] && [ "$ROLE" = "admin" ]; then
    pass "Admin login returned token with role=admin"
else
    fail "Admin login failed. Response: $RESP"
    echo "Aborting — cannot continue without token." && exit 1
fi

# ── Test 3: Login as regular user ─────────────────────────────────────────────
info "Test 3: User login"
RESP=$(curl -s -X POST "$BASE/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"user","password":"User@1234"}')
USER_TOKEN=$(echo "$RESP" | jq -r '.token // empty')
USER_ROLE=$(echo "$RESP" | jq -r '.role // empty')

[ -n "$USER_TOKEN" ] && [ "$USER_ROLE" = "user" ] \
  && pass "User login returned token with role=user" \
  || fail "User login failed. Response: $RESP"

# ── Test 4: Wrong password ────────────────────────────────────────────────────
info "Test 4: Wrong password rejected"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
  -X POST "$BASE/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"wrongpass"}')
[ "$STATUS" = "401" ] && pass "Wrong password returns 401" || fail "Wrong password should return 401 (got $STATUS)"

# ── Test 5: /me endpoint ──────────────────────────────────────────────────────
info "Test 5: /me returns current user"
RESP=$(curl -s "$BASE/api/auth/me" -H "Authorization: Bearer $ADMIN_TOKEN")
USERNAME=$(echo "$RESP" | jq -r '.username // empty')
[ "$USERNAME" = "admin" ] && pass "/me returns correct username" || fail "/me failed. Response: $RESP"

# ── Test 6: No token returns 401 ─────────────────────────────────────────────
info "Test 6: No token returns 401"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE/api/images/list")
[ "$STATUS" = "401" ] && pass "No token returns 401" || fail "No token should return 401 (got $STATUS)"

# ── Test 7: Encrypt image ─────────────────────────────────────────────────────
info "Test 7: Encrypt image"
RESP=$(curl -s -X POST "$BASE/api/images/encrypt" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -F "image=@$TEST_IMAGE")
IMAGE_ID=$(echo "$RESP" | jq -r '.image_id // empty')

if [ -n "$IMAGE_ID" ]; then
    pass "Image encrypted. ID: $IMAGE_ID"
else
    fail "Encrypt failed. Response: $RESP"
    IMAGE_ID=""
fi

# ── Test 8: Check status ──────────────────────────────────────────────────────
if [ -n "$IMAGE_ID" ]; then
    info "Test 8: Image status"
    RESP=$(curl -s "$BASE/api/images/status/$IMAGE_ID" \
      -H "Authorization: Bearer $ADMIN_TOKEN")
    RET_ID=$(echo "$RESP" | jq -r '.image_id // empty')
    [ "$RET_ID" = "$IMAGE_ID" ] && pass "Status returns correct image_id" || fail "Status failed. Response: $RESP"
else
    fail "Test 8 skipped (no image_id from test 7)"
fi

# ── Test 9: Decrypt as admin ──────────────────────────────────────────────────
if [ -n "$IMAGE_ID" ]; then
    info "Test 9: Decrypt image (admin)"
    OUTPUT_FILE=$(mktemp --suffix=.jpg)
    STATUS=$(curl -s -o "$OUTPUT_FILE" -w "%{http_code}" \
      -X POST "$BASE/api/images/decrypt/$IMAGE_ID" \
      -H "Authorization: Bearer $ADMIN_TOKEN")

    if [ "$STATUS" = "200" ] && [ -s "$OUTPUT_FILE" ]; then
        pass "Decrypt returned 200 with image data ($(du -b "$OUTPUT_FILE" | cut -f1) bytes)"
    else
        fail "Decrypt failed (HTTP $STATUS)"
    fi
    rm -f "$OUTPUT_FILE"
else
    fail "Test 9 skipped (no image_id)"
fi

# ── Test 10: User cannot decrypt (RBAC) ──────────────────────────────────────
if [ -n "$IMAGE_ID" ] && [ -n "$USER_TOKEN" ]; then
    info "Test 10: User cannot decrypt (RBAC check)"
    STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
      -X POST "$BASE/api/images/decrypt/$IMAGE_ID" \
      -H "Authorization: Bearer $USER_TOKEN")
    [ "$STATUS" = "403" ] && pass "User decrypt blocked with 403" || fail "RBAC failed — user got $STATUS instead of 403"
else
    fail "Test 10 skipped"
fi

# ── Test 11: Admin list endpoint ──────────────────────────────────────────────
info "Test 11: Admin list images"
RESP=$(curl -s "$BASE/api/images/list" -H "Authorization: Bearer $ADMIN_TOKEN")
COUNT=$(echo "$RESP" | jq -r '.count // empty')
[ -n "$COUNT" ] && pass "List returned count=$COUNT" || fail "List failed. Response: $RESP"

# ── Test 12: User cannot list ─────────────────────────────────────────────────
info "Test 12: User cannot list images (RBAC check)"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
  "$BASE/api/images/list" -H "Authorization: Bearer $USER_TOKEN")
[ "$STATUS" = "403" ] && pass "User list blocked with 403" || fail "RBAC failed — user got $STATUS instead of 403"

# ── Test 13: Upload non-image file ────────────────────────────────────────────
info "Test 13: Non-image file rejected"
FAKE=$(mktemp --suffix=.jpg)
echo "<?php echo 'hacked'; ?>" > "$FAKE"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
  -X POST "$BASE/api/images/encrypt" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -F "image=@$FAKE")
[ "$STATUS" = "400" ] && pass "Non-image file rejected with 400" || fail "Non-image should return 400 (got $STATUS)"
rm -f "$FAKE"

# ── Test 14: Decrypt non-existent image ───────────────────────────────────────
info "Test 14: Decrypt non-existent image returns 404"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
  -X POST "$BASE/api/images/decrypt/00000000-0000-0000-0000-000000000000" \
  -H "Authorization: Bearer $ADMIN_TOKEN")
[ "$STATUS" = "404" ] && pass "Non-existent image returns 404" || fail "Should return 404 (got $STATUS)"

# ── Cleanup ───────────────────────────────────────────────────────────────────
rm -f "$TEST_IMAGE"

# ── Summary ───────────────────────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════"
TOTAL=$((PASS + FAIL))
echo -e "  Results: ${GREEN}${PASS} passed${NC} / ${RED}${FAIL} failed${NC} / ${TOTAL} total"
echo "════════════════════════════════════════"

[ "$FAIL" -eq 0 ] && exit 0 || exit 1
