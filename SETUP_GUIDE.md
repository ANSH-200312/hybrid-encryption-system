# SETUP GUIDE
## Step-by-Step: Run on Windows, Mac, and Linux

---

## WINDOWS

### Step 1 — Install Docker Desktop
1. Go to: https://www.docker.com/products/docker-desktop
2. Click **"Download for Windows"**
3. Run the installer (accept all defaults)
4. Restart your computer when prompted
5. Open **Docker Desktop** from Start menu
6. Wait until the whale icon in the taskbar is **green/steady** (not animating)

> **If asked about WSL 2:** Click "Accept" and let it install. This is required.

### Step 2 — Open a terminal
Press `Win + R`, type `cmd`, press Enter.
Or use Windows Terminal / PowerShell.

### Step 3 — Extract the project
```
Right-click hybrid-enc.zip → Extract All → Choose a folder → Extract
```

### Step 4 — Navigate to project
```cmd
cd C:\path\to\hybrid-enc
```
(Replace with wherever you extracted it)

### Step 5 — Create your secrets
```cmd
python -c "import secrets; print(secrets.token_hex(32))"
python -c "import secrets; print(secrets.token_hex(16))"
```
Copy both outputs.

### Step 6 — Edit .env file
```cmd
notepad .env
```
Replace the placeholder values:
```
JWT_SECRET_KEY=<paste first output here>
SERVICE_API_KEY=<paste second output here>
```
Save and close Notepad.

### Step 7 — Build and start
```cmd
docker-compose up --build
```
First run takes 5–10 minutes. You will see lots of text — this is normal.

Wait until you see both:
```
aes-service   | [INFO] Starting gunicorn...
rsa-service   | Started HybridEncryptionApplication in X seconds
```

### Step 8 — Test
Open your browser and go to:
```
http://localhost:5000/api/images/health
```
You should see: `{"service":"python-aes","status":"ok"}`

---

## MAC

### Step 1 — Install Docker Desktop
1. Go to: https://www.docker.com/products/docker-desktop
2. Click the **Apple chip** or **Intel chip** version
   - To check: Click Apple menu → About This Mac → look for "Apple M1/M2/M3" or "Intel"
3. Open the downloaded `.dmg` file
4. Drag Docker to Applications
5. Open Docker from Applications
6. Click "Accept" on the terms
7. Wait for the whale icon in the menu bar to stop animating

### Step 2 — Open Terminal
Press `Cmd + Space`, type `Terminal`, press Enter.

### Step 3 — Navigate to project
```bash
cd ~/Downloads/hybrid-enc
# or wherever you extracted it
```

### Step 4 — Create secrets
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
python3 -c "import secrets; print(secrets.token_hex(16))"
```

### Step 5 — Edit .env
```bash
nano .env
```
Replace the placeholder lines. Press `Ctrl+O` to save, `Ctrl+X` to exit.

### Step 6 — Build and start
```bash
docker-compose up --build
```

### Step 7 — Test
```bash
curl http://localhost:5000/api/images/health
```

---

## LINUX (Ubuntu / Debian)

### Step 1 — Install Docker
```bash
sudo apt update
sudo apt install -y docker.io docker-compose-plugin
sudo usermod -aG docker $USER
newgrp docker
```

### Step 2 — Navigate to project
```bash
cd ~/hybrid-enc
```

### Step 3 — Create secrets
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
python3 -c "import secrets; print(secrets.token_hex(16))"
```

### Step 4 — Edit .env
```bash
nano .env
```
Replace placeholder values. Save with `Ctrl+O`, exit with `Ctrl+X`.

### Step 5 — Build and start
```bash
docker-compose up --build
```

---

## TESTING THE API

### Option A: Browser (basic)
Visit: `http://localhost:5000/api/images/health`

### Option B: curl (command line)

**Login as admin:**
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"admin\",\"password\":\"Admin@1234\"}"
```
Copy the `token` value from the response.

**Encrypt an image:**
```bash
curl -X POST http://localhost:5000/api/images/encrypt \
  -H "Authorization: Bearer PASTE_TOKEN_HERE" \
  -F "image=@/path/to/any/photo.jpg"
```
Copy the `image_id` from the response.

**Decrypt (admin only):**
```bash
curl -X POST http://localhost:5000/api/images/decrypt/PASTE_IMAGE_ID_HERE \
  -H "Authorization: Bearer PASTE_TOKEN_HERE" \
  --output recovered.jpg
```

**Try to decrypt as user (should fail with 403):**
```bash
# First login as user
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"user\",\"password\":\"User@1234\"}"

# Try decrypt with user token — expect: {"error":"Admin access required"}
curl -X POST http://localhost:5000/api/images/decrypt/PASTE_IMAGE_ID_HERE \
  -H "Authorization: Bearer USER_TOKEN_HERE"
```

### Option C: Automated test script
```bash
# Linux / Mac
chmod +x test.sh && ./test.sh

# Windows (Git Bash or WSL)
bash test.sh
```

### Option D: Postman
1. Open Postman
2. Click **Import** → drag `docs/postman_collection.json`
3. Click the collection → **Variables** → set `base_url` to `http://localhost:5000`
4. Run **Login - Admin** (auto-saves token)
5. Run **Encrypt Image** (select any .jpg or .png)
6. Run **Decrypt Image**
7. Run **Decrypt as User** — verify you get 403

---

## RUNNING TESTS

### Python unit tests (no Docker needed)
```bash
cd python-service

# Install dependencies
pip3 install -r requirements.txt pytest

# Run all tests
pytest tests/ -v

# Run only AES tests
pytest tests/test_aes_service.py -v

# Run only route tests
pytest tests/test_routes.py -v
```

### Java unit tests (no Docker needed)
Requires Maven or Java 21 installed.
```bash
cd java-service
mvn test
```

---

## USEFUL COMMANDS

| What | Command |
|------|---------|
| Start (background) | `docker-compose up -d` |
| Start with logs | `docker-compose up` |
| Stop | `docker-compose down` |
| Reset all data | `docker-compose down -v` |
| View all logs | `docker-compose logs -f` |
| Python logs only | `docker-compose logs -f python-service` |
| Java logs only | `docker-compose logs -f java-service` |
| Rebuild after changes | `docker-compose up --build` |
| Check containers | `docker-compose ps` |

---

## DEFAULT CREDENTIALS

| Username | Password | Role | Can Encrypt | Can Decrypt |
|----------|----------|------|:-----------:|:-----------:|
| `admin` | `Admin@1234` | admin | ✅ | ✅ |
| `user` | `User@1234` | user | ✅ | ❌ |

---

## TROUBLESHOOTING

### "Port 5000 is already in use"
Edit `docker-compose.yml`, change:
```yaml
ports:
  - "5001:5000"   # use 5001 instead
```
Then access the app at `http://localhost:5001`

### "Docker is not running"
Open Docker Desktop and wait for the whale icon to be steady.

### "SERVICE_API_KEY not set" / "JWT_SECRET_KEY not set"
Your `.env` file is missing or still has placeholder values.
```bash
cat .env    # check contents
```
Make sure both values are filled in (not the placeholder text).

### 502 error on encrypt
Java service is still starting up. Wait 30 seconds and try again.
```bash
docker-compose logs java-service | tail -5
```
Wait until you see `Started HybridEncryptionApplication`.

### 401 on API calls
Your JWT token has expired (1 hour lifetime). Log in again to get a new token.

### 403 on decrypt
You're authenticated as `user`. Log in as `admin` to decrypt images.

### Docker runs out of memory building Java
Go to Docker Desktop → Settings → Resources → Memory → increase to at least 4 GB.

### Want a completely fresh start
```bash
docker-compose down -v          # removes containers and data volumes
docker system prune -f          # removes unused images
docker-compose up --build       # rebuild everything from scratch
```
