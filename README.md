# Smart City Cloud Planner

A complete Scalable Cloud Programming CA project that includes:
- **Frontend web application** for user input and results
- **Own backend API** with queue-based asynchronous processing
- **Partner/classmate-style API** adapter service
- **Public API integrations** with Open-Meteo and REST Countries
- **Dockerised deployment** with a clean local setup
- **Testing, CI workflow, and cloud deployment guidance**

## 1. Service Composition
This project demonstrates 4 web services:
1. **Own backend service** (`backend/main.py`)
2. **Partner/classmate service** (`mock_classmate_service/main.py`) — replace this URL with your actual classmate API before submission if needed
3. **Open-Meteo API** for geocoding and weather
4. **REST Countries API** for country metadata

## 2. Main Features
- User enters city, budget, days, and interests
- Frontend calls the backend API
- Backend pushes the request into a queue and processes it asynchronously
- Backend aggregates data from public services and the partner service
- Frontend polls for completion and renders a polished cloud-style dashboard

## 3. Architecture
### Local architecture
```text
Browser UI -> Backend API -> Queue/Worker -> Public APIs + Partner API
```

### Recommended scalable cloud architecture
```text
CloudFront / Frontend Hosting
        |
API Gateway / Load Balancer
        |
ECS Fargate / App Runner backend replicas
        |
SQS queue -> Worker replicas / Lambda consumers
        |
Public APIs + Partner API
```

## 4. Why this fits the brief
- Frontend accepts user input
- Frontend solution consumes multiple services
- Includes your own backend service
- Includes a classmate-style external service
- Includes publicly available APIs
- Uses queue-based processing to justify scalable design
- Can be deployed to public cloud using containers and autoscaling

## 5. Local Run (Docker)
```bash
docker compose up --build
```
Then open:
- Frontend: http://localhost:8000
- Backend docs: http://localhost:8001/docs
- Partner API docs: http://localhost:8002/docs

## 6. Local Run (without Docker)
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn mock_classmate_service.main:app --host 0.0.0.0 --port 8002
uvicorn backend.main:app --host 0.0.0.0 --port 8001
python -m http.server 8000 --directory frontend
```

## 7. Test
```bash
pytest
```

## 8. What to customise before final submission
- Replace the mock classmate endpoint with a real classmate API
- Add screenshots of deployment and test results to your report
- Add your NCI coversheet to the final PDF
- Record a 4-minute demo

## 9. Suggested report sections
1. Abstract
2. Introduction and objectives
3. Requirements and specification
4. Architecture and design justification
5. Implementation
6. CI/CD and deployment
7. Reflection and conclusions
8. References
