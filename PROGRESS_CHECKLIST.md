# SySA Project Progress Checklist

This checklist tracks the implementation progress based on the plan outlined in `SySA_Gemini_Plan.md`.

# SySA Project Progress Checklist

This checklist tracks the implementation progress based on the plan outlined in `SySA_Gemini_Plan.md`.

**Top 3 Priorities (Next Steps):**
1.  Implement file downloading (PDF, DOCX, HTML) (FR2) - (Importance: 9)
2.  Set up Raw File Storage (e.g., local FS initially, S3/GCS later) - (Importance: 9)
3.  Implement file type detection (8) - (Importance: 8)

---

## Phase 1: Core Backend & Data Pipeline

**1. Project Setup & Foundation**
*Goal: Establish the basic code repository, project structure, dependencies, and essential utilities like logging.*
- [x] Initialize Git repository (`.gitignore`, `README.md`) (10)
- [x] Set up project structure (`pyproject.toml`, `src/`) (10)
- [x] Configure basic logging (7) - *Initial setup done*
- [x] Set up virtual environment and dependencies (10)

**2. Scraper Service (Component C)**
*Goal: Build the component responsible for finding potential syllabus URLs on target websites and downloading the corresponding files, while respecting website policies.*
- [ ] Implement basic URL discovery logic (FR1) (8) - *Started: Basic spider structure created*
- [ ] Implement file downloading (PDF, DOCX, HTML) (FR2) (9)
- [ ] Implement `robots.txt` adherence (LEC1) (7) - *Partially handled by Scrapy default*
- [ ] Implement basic rate limiting (LEC2) (7) - *Partially handled by Scrapy settings*
- [ ] Integrate with Task Queue (Publish `parse_file` tasks) (6)
- [ ] Unit tests for scraper logic (TDD) (7)

**3. Parser Service (Component D)**
*Goal: Develop the service that takes downloaded files, identifies their type (PDF, DOCX, HTML), extracts the raw text content, and potentially pulls out basic metadata.*
- [ ] Implement file type detection (8)
- [x] Implement PDF text extraction (FR3) (9)
- [ ] Implement DOCX text extraction (FR3) (8)
- [ ] Implement HTML text extraction (FR3) (8)
- [ ] Implement basic metadata extraction (FR4) (6)
- [ ] Implement error handling for parsing failures (NFR2) (7)
- [ ] Integrate with Task Queue (Consume `parse_file`, Publish `process_text` tasks) (6)
- [ ] Integrate with Data Store (Save extracted text/metadata) (FR5) (8)
- [ ] Unit tests for parsing logic (TDD) (7) - *Partially done for PDF*

**4. Data Store (Component G)**
*Goal: Set up the persistence layer, including storage for raw downloaded files and a structured database (PostgreSQL) for metadata, extracted text references, and processing status.*
- [ ] Set up Raw File Storage (e.g., local FS initially, S3/GCS later) (9)
- [x] Design and implement Metadata Database schema (PostgreSQL) (3.3) (10) - *Initial SQL schema created*
- [ ] Set up Vector/Similarity Storage (Initial decision: PostgreSQL table or files) (7)

**5. Processor/Vectorizer Service (Component E)**
*Goal: Create the component that cleans the extracted text and converts it into numerical representations (vectors, initially TF-IDF) suitable for similarity analysis.*
- [ ] Implement text cleaning/normalization (FR6) (7)
- [ ] Implement TF-IDF vectorization (FR7) (8)
- [ ] Integrate with Task Queue (Consume `process_text` tasks) (6)
- [ ] Integrate with Data Store (Read text, save vectors) (8)
- [ ] Unit tests for processing/vectorization (TDD) (7)

**6. Similarity Engine Service (Component F)**
*Goal: Implement the core logic for calculating similarity scores between syllabi based on their vector representations (starting with Cosine Similarity) and storing these results.*
- [ ] Implement Cosine Similarity calculation (FR8) (8)
- [ ] Integrate with Data Store (Read vectors, save similarity scores) (FR9) (8)
- [ ] Decide on similarity storage strategy (Top N vs. Full Matrix vs. ANN Index) (6)
- [ ] Unit tests for similarity calculation (TDD) (7)

**7. API Service (Component H)**
*Goal: Provide an interface (initially internal) to query the collected data, allowing retrieval of syllabus details and their calculated similarities.*
- [ ] Set up basic API framework (e.g., FastAPI) (5)
- [ ] Implement endpoint to retrieve syllabus details (FR10) (5)
- [ ] Implement endpoint to retrieve similar syllabi (FR11) (6)
- [ ] Integrate with Data Store (Query metadata and similarity) (5)
- [ ] Unit tests for API endpoints (TDD) (5)

**8. Orchestration & Workflow**
*Goal: Define and manage the sequence of operations (scrape -> parse -> process -> analyze) using task queues and a scheduler to ensure tasks run reliably and in the correct order.*
- [ ] Choose and set up Scheduler/Orchestrator (e.g., Celery Beat, Prefect) (Component A) (6)
- [ ] Choose and set up Task Queue (e.g., Redis, RabbitMQ) (Component B) (7)
- [ ] Define initial workflow (Scrape -> Parse -> Process -> Analyze) (7)

**9. Testing & CI/CD**
*Goal: Establish automated testing practices (unit, integration) and a Continuous Integration pipeline to ensure code quality and catch regressions early.*
- [x] Set up testing framework (pytest) (10)
- [ ] Implement initial integration tests (6)
- [ ] Set up basic CI pipeline (e.g., GitHub Actions) to run tests and linters (5)

**10. Configuration & Monitoring**
*Goal: Implement mechanisms for configuring system parameters (like target sites, rate limits) and monitoring the system's health and progress.*
- [ ] Implement configuration management (e.g., environment variables, config files) (NFR6) (7)
- [x] Set up basic monitoring/logging infrastructure (NFR7) (6) - *Basic logging configured*

## Phase 2: Scaling & Enhancements (Future Work)
*Goal: Outline potential future improvements focusing on broader capabilities, robustness, scalability, user experience, and operational maturity.*

*(Importance scores omitted for Phase 2 as focus is on Phase 1)*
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
