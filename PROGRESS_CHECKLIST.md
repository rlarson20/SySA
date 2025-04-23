# SySA Project Progress Checklist

This checklist tracks the implementation progress based on the plan outlined in `SySA_Gemini_Plan.md`.

## Phase 1: Core Backend & Data Pipeline

**1. Project Setup & Foundation**
- [ ] Initialize Git repository (`.gitignore`, `README.md`)
- [ ] Set up project structure (`pyproject.toml`, `src/`)
- [ ] Configure basic logging
- [ ] Set up virtual environment and dependencies

**2. Scraper Service (Component C)**
- [ ] Implement basic URL discovery logic (FR1)
- [ ] Implement file downloading (PDF, DOCX, HTML) (FR2)
- [ ] Implement `robots.txt` adherence (LEC1)
- [ ] Implement basic rate limiting (LEC2)
- [ ] Integrate with Task Queue (Publish `parse_file` tasks)
- [ ] Unit tests for scraper logic (TDD)

**3. Parser Service (Component D)**
- [ ] Implement file type detection
- [ ] Implement PDF text extraction (FR3)
- [ ] Implement DOCX text extraction (FR3)
- [ ] Implement HTML text extraction (FR3)
- [ ] Implement basic metadata extraction (FR4)
- [ ] Implement error handling for parsing failures (NFR2)
- [ ] Integrate with Task Queue (Consume `parse_file`, Publish `process_text` tasks)
- [ ] Integrate with Data Store (Save extracted text/metadata) (FR5)
- [ ] Unit tests for parsing logic (TDD)

**4. Data Store (Component G)**
- [ ] Set up Raw File Storage (e.g., local FS initially, S3/GCS later)
- [ ] Design and implement Metadata Database schema (PostgreSQL) (3.3)
- [ ] Set up Vector/Similarity Storage (Initial decision: PostgreSQL table or files)

**5. Processor/Vectorizer Service (Component E)**
- [ ] Implement text cleaning/normalization (FR6)
- [ ] Implement TF-IDF vectorization (FR7)
- [ ] Integrate with Task Queue (Consume `process_text` tasks)
- [ ] Integrate with Data Store (Read text, save vectors)
- [ ] Unit tests for processing/vectorization (TDD)

**6. Similarity Engine Service (Component F)**
- [ ] Implement Cosine Similarity calculation (FR8)
- [ ] Integrate with Data Store (Read vectors, save similarity scores) (FR9)
- [ ] Decide on similarity storage strategy (Top N vs. Full Matrix vs. ANN Index)
- [ ] Unit tests for similarity calculation (TDD)

**7. API Service (Component H)**
- [ ] Set up basic API framework (e.g., FastAPI)
- [ ] Implement endpoint to retrieve syllabus details (FR10)
- [ ] Implement endpoint to retrieve similar syllabi (FR11)
- [ ] Integrate with Data Store (Query metadata and similarity)
- [ ] Unit tests for API endpoints (TDD)

**8. Orchestration & Workflow**
- [ ] Choose and set up Scheduler/Orchestrator (e.g., Celery Beat, Prefect) (Component A)
- [ ] Choose and set up Task Queue (e.g., Redis, RabbitMQ) (Component B)
- [ ] Define initial workflow (Scrape -> Parse -> Process -> Analyze)

**9. Testing & CI/CD**
- [ ] Set up testing framework (pytest)
- [ ] Implement initial integration tests
- [ ] Set up basic CI pipeline (e.g., GitHub Actions) to run tests and linters

**10. Configuration & Monitoring**
- [ ] Implement configuration management (e.g., environment variables, config files) (NFR6)
- [ ] Set up basic monitoring/logging infrastructure (NFR7)

## Phase 2: Scaling & Enhancements (Future Work)

- [ ] Enhance Scraper (JS rendering, broader site support)
- [ ] Enhance Parser (OCR, more formats)
- [ ] Implement advanced Similarity Metrics (Embeddings, Topic Models)
- [ ] Improve Metadata Extraction (NLP for details)
- [ ] Implement Delta Processing
- [ ] Develop User Interface
- [ ] Implement PII Detection/Handling (LEC5)
- [ ] Optimize for Scale (ANN, DB scaling)
- [ ] Containerize with Docker/Docker Compose
- [ ] Deploy to Cloud Infrastructure (IaC)
- [ ] Advanced Monitoring & Alerting
- [ ] Legal & Ethical Review (LEC3, LEC4)
