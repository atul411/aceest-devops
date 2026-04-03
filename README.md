# ACEest Fitness & Gym — DevOps CI/CD Project

A Flask REST API for fitness and gym management, fully containerized with Docker and automated via GitHub Actions and Jenkins.

---

## Project Structure

```
aceest-devops/
├── app.py                        # Flask application
├── requirements.txt              # Python dependencies
├── test_app.py                   # Pytest test suite
├── Dockerfile                    # Container definition
└── .github/
    └── workflows/
        └── main.yml              # GitHub Actions CI/CD pipeline
```

---

## Local Setup & Execution

### Prerequisites
- Python 3.11+
- Docker

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/aceest-devops.git
cd aceest-devops
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Flask app
```bash
python app.py
```
The API will be available at `http://localhost:5000`.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/clients` | List all clients |
| POST | `/clients` | Add a new client |
| GET | `/clients/<name>` | Get client details |
| POST | `/clients/<name>/program` | Generate a fitness program |
| GET | `/clients/<name>/workouts` | List client workouts |
| POST | `/clients/<name>/workouts` | Log a workout |
| GET | `/clients/<name>/membership` | Check membership status |
| GET | `/clients/<name>/progress` | View weekly adherence |
| POST | `/clients/<name>/progress` | Log weekly progress |

### Example: Add a client
```bash
curl -X POST http://localhost:5000/clients \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "age": 28, "weight": 65.0, "membership_status": "Active"}'
```

---

## Running Tests Manually

### Locally with pytest
```bash
pytest test_app.py -v
```

### Inside Docker
```bash
docker build -t aceest-fitness .
docker run --rm aceest-fitness pytest test_app.py -v
```

---

## Docker

### Build the image
```bash
docker build -t aceest-fitness .
```

### Run the container
```bash
docker run -p 5000:5000 aceest-fitness
```

---

## GitHub Actions — CI/CD Pipeline

The pipeline is defined in `.github/workflows/main.yml` and triggers on every **push** or **pull request**.

### Stages

| Stage | What it does |
|-------|-------------|
| **Lint** | Runs `flake8` to check code style and syntax errors |
| **Docker Build** | Builds the Docker image from the `Dockerfile` |
| **Automated Testing** | Runs the full Pytest suite inside the Docker container |

Every push must pass all three stages before code is considered stable.

---

## Jenkins BUILD Integration

Jenkins handles the BUILD phase as a secondary quality gate.

### Setup Steps

1. **Install Jenkins** (local or Docker):
   ```bash
   docker run -p 8080:8080 jenkins/jenkins:lts
   ```

2. **Create a Freestyle Project** in Jenkins:
   - Go to `New Item` → `Freestyle Project`
   - Under **Source Code Management**, select Git and enter your repo URL
   - Set **Build Trigger**: Poll SCM or GitHub webhook

3. **Add Build Steps** (Execute Shell):
   ```bash
   pip install -r requirements.txt
   flake8 app.py --max-line-length=120
   pytest test_app.py -v
   ```

4. **Save and Build** — Jenkins pulls the latest code from GitHub and runs the build. A failed test or lint error will mark the build as FAILED, acting as a quality gate before deployment.

### Integration Flow

```
Developer pushes code
        │
        ▼
  GitHub Actions         ← Automated: lint → docker build → pytest in container
        │
        ▼
    Jenkins BUILD         ← Pulls from GitHub, runs clean build + tests
        │
        ▼
  Build Passes ✓          ← Code is verified and ready
```
