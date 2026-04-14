# Hybrid Secure Image Encryption System
### AES-256-CBC (Python/Flask) + RSA-2048/OAEP (Java/Spring Boot) + JWT Auth + RBAC

---

## Folder Structure

```
hybrid-enc/
├── .env                                ← Root secrets (never commit)
├── .gitignore
├── docker-compose.yml                  ← Production config
├── docker-compose.override.yml         ← Dev overrides (hot-reload, ports)
├── test.sh                             ← Automated curl test suite
├── README.md
│
├── python-service/                     ── AES Encryption Service  :5000
│   ├── server.py                       ← Entry point (gunicorn / flask)
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── .env
│   ├── app/
│   │   ├── __init__.py                 ← Flask app factory
│   │   ├── middleware/auth.py          ← JWT decode, @token_required, @admin_required
│   │   ├── routes/auth.py             ← POST /api/auth/login, GET /api/auth/me
│   │   ├── routes/images.py           ← encrypt, decrypt, list, status, health
│   │   ├── services/aes_service.py    ← AES-256-CBC + magic bytes validation
│   │   └── services/rsa_client.py     ← HTTP client → Java service
│   └── tests/
│       ├── test_aes_service.py        ← AES unit tests
│       └── test_routes.py             ← Flask route integration tests
│
├── java-service/                       ── RSA Key Service  :8080 (internal)
│   ├── pom.xml
│   ├── Dockerfile
│   └── src/
│       ├── main/java/com/hybridenc/
│       │   ├── App.java               ← Entry point
│       │   ├── controller/KeyController.java       ← encrypt/decrypt/public/health
│       │   ├── service/RSAService.java             ← RSA-2048 OAEP keygen + ops
│       │   ├── security/ApiKeyFilter.java          ← X-Service-Key validation
│       │   ├── security/SecurityConfig.java
│       │   └── exception/GlobalExceptionHandler.java
│       └── test/java/com/hybridenc/
│           ├── service/RSAServiceTest.java         ← RSA unit tests
│           └── controller/KeyControllerTest.java   ← Controller tests
│
└── docs/
    └── postman_collection.json         ← Import into Postman for GUI testing
```

---

## Quick Start

### Step 1 — Generate secrets
```bash
python3 -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_hex(32))"
python3 -c "import secrets; print('SERVICE_API_KEY=' + secrets.token_hex(16))"
```

### Step 2 — Set secrets in `.env`
```env
JWT_SECRET_KEY=<paste jwt value here>
SERVICE_API_KEY=<paste service key here>
```

### Step 3 — Build and start
```bash
docker-compose up --build
```
First build: ~5-8 min (Java compiles). Later starts: ~30 sec.

### Step 4 — Verify
```bash
curl http://localhost:5000/api/images/health
# → {"status":"ok","service":"python-aes"}
```

---

## API Endpoints

| Method | URL | Auth | Role | Description |
|--------|-----|------|------|-------------|
| GET | `/api/images/health` | None | — | Health check |
| POST | `/api/auth/login` | None | — | Get JWT token |
| GET | `/api/auth/me` | Bearer | Any | Current user info |
| POST | `/api/images/encrypt` | Bearer | Any | Upload + encrypt image |
| POST | `/api/images/decrypt/<id>` | Bearer | **admin** | Decrypt image |
| GET | `/api/images/list` | Bearer | **admin** | List all images |
| GET | `/api/images/status/<id>` | Bearer | Any | Image metadata |

---

## Test

### Automated curl tests (all 14 checks)
```bash
chmod +x test.sh && ./test.sh
```

### Python unit + integration tests
```bash
cd python-service
pip install -r requirements.txt pytest
pytest tests/ -v
```

### Java tests
```bash
cd java-service
mvn test
```

### Postman
1. Open Postman → Import → `docs/postman_collection.json`
2. Set collection variable `base_url` = `http://localhost:5000`
3. Run **Login - Admin** first (auto-saves token)
4. Run **Encrypt Image** (select a .jpg file)
5. Run **Decrypt Image**
6. Run **Decrypt as User** (should get 403)

---

## Default Credentials

| Username | Password | Role | Encrypt | Decrypt |
|----------|----------|------|---------|---------|
| `admin` | `Admin@1234` | admin | ✅ | ✅ |
| `user` | `User@1234` | user | ✅ | ❌ |

Override in `.env`:
```bash
# Generate:  python3 -c "import bcrypt; print(bcrypt.hashpw(b'YourPass', bcrypt.gensalt()).decode())"
ADMIN_HASH=$2b$12$...
USER_HASH=$2b$12$...
```

---

## Encryption Flow

```
  USER UPLOADS IMAGE
         │
         ▼
  Python: validate magic bytes
         │
         ▼
  Python: AES-256-CBC encrypt
         │  → ciphertext (saved to disk)
         │  → raw AES key (sent to Java)
         │
         ▼ POST /api/keys/encrypt  (X-Service-Key header)
  Java:  RSA-2048/OAEP encrypt AES key
         │  → encrypted AES key (saved to disk with metadata)
         │
         ▼
  Return image_id to client

  ─────────── DECRYPT (admin only) ───────────

  POST /api/images/decrypt/<id>
         │
         ▼ POST /api/keys/decrypt
  Java:  RSA private key → recover AES key
         │
         ▼
  Python: AES-CBC decrypt ciphertext
         │
         ▼
  Stream original image back to client
```

---

## Useful Commands

```bash
# Logs
docker-compose logs -f
docker-compose logs -f python-service
docker-compose logs -f java-service

# Restart one service
docker-compose restart python-service

# Full reset (clears all encrypted data + RSA keys)
docker-compose down -v

# Production start (no dev overrides)
docker-compose -f docker-compose.yml up -d

# Rebuild after code change
docker-compose up --build
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Port 5000 already in use | Change `"5000:5000"` → `"5001:5000"` in docker-compose.yml |
| `SERVICE_API_KEY not set` | Check `.env` file exists and has both keys filled in |
| `JWT_SECRET_KEY not set` | Same — check `.env` |
| 502 on encrypt | Java still booting — wait 30s, retry |
| 401 on API calls | Token expired (1h) — login again |
| 403 on decrypt | Logged in as `user` — use admin credentials |
| Java build fails in Docker | Ensure Docker has 4GB RAM (Docker Desktop → Settings → Resources) |
| `UPLOAD_FOLDER` errors | Volume `encrypted_data` not mounted — run `docker-compose down -v && docker-compose up` |
