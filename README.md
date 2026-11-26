# Event Sync Service

A full-stack meeting reconciliation service that consolidates
CRM and Calendar records into a unified, traceable meeting view.

The solution addresses cross-source entity matching, data quality
issues, duplicate identification, conflict resolution, and
field-level provenance while preserving the integrity of the
original source records.

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Port 8000 available on the host machine
- Internet access for the initial image build

### Run the Application

```bash
docker compose up --build
```

| Service                | Endpoint                          |
| ---------------------- | --------------------------------- |
| Application            | http://localhost:8000             |
| API Documentation      | http://localhost:8000/docs        |
| Health Check           | http://localhost:8000/api/health  |
| Reconciliation Summary | http://localhost:8000/api/summary |

The application runs within a single container. No additional
Python or Node.js setup is required on the host machine.

### Operational Commands

```bash
# Run in detached mode
docker compose up --build -d

# Inspect container status
docker compose ps

# Monitor application logs
docker compose logs -f

# Stop the application
docker compose down
```

## Technology Stack

| Layer            | Technology                 |
| ---------------- | -------------------------- |
| Backend          | Python 3.13, FastAPI       |
| Frontend         | React, TypeScript, Vite    |
| Data Validation  | Pydantic                   |
| Data Processing  | Python Standard Library    |
| Storage          | In-memory                  |
| API              | REST, OpenAPI              |
| Testing          | Pytest, FastAPI TestClient |
| Static Analysis  | ESLint, TypeScript         |
| Containerization | Docker, Docker Compose     |
| Version Control  | Git                        |

## System Architecture

```text
CRM JSON                 Calendar JSON
    |                          |
    +------------+-------------+
                 |
          Ingestion Layer
                 |
        Normalization Layer
                 |
         Common Event Model
                 |
       Weighted Matching Engine
                 |
        Duplicate Detection
                 |
        Reconciliation Engine
                 |
       Conflict Resolution and
       Field-Level Provenance
                 |
         Application State
                 |
          FastAPI REST API
                 |
      React + TypeScript UI
```

The application follows a modular, layered architecture,
separating ingestion, normalization, matching, reconciliation,
API, and presentation responsibilities.

The reconciliation pipeline executes during application startup.
Processed records are retained in application state to avoid
recomputing reconciliation results for every API request.

The core business logic remains independent of the API and
presentation layers, enabling isolated testing and future
integration with persistent storage or external data sources.

## Project Structure

```text
fsd-take-home-assessment/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py
│   │   ├── models/
│   │   │   ├── event.py
│   │   │   └── meeting.py
│   │   ├── services/
│   │   │   ├── ingestion.py
│   │   │   ├── normalizer.py
│   │   │   ├── matcher.py
│   │   │   └── reconciler.py
│   │   ├── utils/
│   │   │   └── normalization.py
│   │   └── main.py
│   ├── tests/
│   │   ├── test_api.py
│   │   └── test_reconciliation.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   ├── types/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   └── index.css
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.ts
├── data/
│   ├── crm_events.json
│   └── calendar_events.json
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── README.md
├── AI_COLLABORATION.md
└── problem_statement.md
```

## Reconciliation Strategy

### Data Ingestion and Normalization

Source-specific records are transformed into a common Pydantic
event model before matching and reconciliation.

The normalization layer handles inconsistent field structures,
date formats, malformed email addresses, missing timestamps,
invalid attendee information, and status representations.

Explicit timezone offsets are preserved. Missing information
is not replaced with unsupported assumptions.

Normalization warnings and original source records are retained
throughout the reconciliation pipeline to maintain traceability.

### Entity Matching

CRM and Calendar records do not share a common meeting identifier.
A deterministic, weighted matching strategy is used to identify
records representing the same meeting.

| Matching Signal             | Maximum Weight |
| --------------------------- | -------------: |
| Client identity             |              4 |
| Relationship owner identity |              2 |
| Meeting title similarity    |              3 |
| Meeting time proximity      |              3 |
| Total                       |             12 |

The recorded meeting date is used as an initial eligibility
condition.

Additional eligibility rules consider participant identity,
title similarity, timestamp availability, and time proximity.

Title comparison incorporates normalized tokens and selected
domain-specific abbreviations, including DD, LPAC, and QBR.

Ambiguous candidates with insufficient score separation are
not automatically merged.

Matching scores represent heuristic evidence rather than
statistical probabilities.

The strategy intentionally prioritizes avoiding incorrect
merges over maximizing the number of matched records.

### Duplicate Detection

Multiple Calendar records associated with the same CRM meeting
are evaluated using organizer identity, shared attendees,
title similarity, temporal proximity, overlapping intervals,
and recurrence information.

The strongest candidate is retained as the primary Calendar
record. Additional candidates classified as likely duplicates
are consolidated without discarding their source information.

Recurring meetings on separate dates remain distinct
meeting occurrences.

Unmatched records are retained in the unified output.

### Conflict Resolution and Provenance

Reconciliation is performed at field level rather than
selecting an entire record from a single source.

| Field Category                 | Preferred Source |
| ------------------------------ | ---------------- |
| Meeting title                  | CRM              |
| Client and company information | CRM              |
| Relationship owner             | CRM              |
| Meeting type and status        | CRM              |
| Business notes                 | CRM              |
| Meeting date and timestamps    | Calendar         |
| Location                       | Calendar         |
| Organizer and attendees        | Calendar         |
| Description and recurrence     | Calendar         |

CRM is prioritized for business-related information, while
Calendar is prioritized for scheduling-related information.

When a preferred source does not provide a value, an available
alternative is selected.

Each resolved field retains its selected value, originating
source, source identifier, alternative values, conflict
indicator, and additional explanation where applicable.

Source precedence represents an explicit business assumption
rather than an unconditional guarantee of data accuracy.

### Timezone Handling

Timezone-aware timestamps retain their original offsets.

Where timezone information is incomplete, matching considers
available clock times and other supporting attributes without
assuming an unsupported timezone conversion.

Timezone ambiguity is exposed in the reconciliation output.

## Reconciliation Results

| Metric                            | Result |
| --------------------------------- | -----: |
| CRM source records                |     20 |
| Calendar source records           |     22 |
| Total source records              |     42 |
| Cross-source matching candidates  |     18 |
| Unified meetings                  |     24 |
| Merged meetings                   |     17 |
| CRM-only meetings                 |      3 |
| Calendar-only meetings            |      4 |
| Meetings with conflicts           |     17 |
| Likely duplicates                 |      1 |
| Meetings with validation warnings |      4 |
| Original source records preserved |     42 |

All source records are accounted for in the reconciled output.

The results reflect the implemented matching and reconciliation
policies rather than an independently verified ground truth.

Conflict indicators are conservative and may include differences
in representation that do not constitute substantive business
conflicts.

## Representative Reconciliation Scenarios

| Scenario                     | Resolution                               |
| ---------------------------- | ---------------------------------------- |
| Different source identifiers | Attribute-based entity matching          |
| Inconsistent meeting titles  | Normalized token comparison              |
| Missing timestamps           | Available source fallback                |
| Malformed dates and emails   | Normalization with retained warnings     |
| Location conflicts           | Calendar precedence with CRM alternative |
| Status conflicts             | CRM precedence with Calendar alternative |
| Timezone ambiguity           | Preserve source offsets and uncertainty  |
| Likely duplicates            | Consolidation with source preservation   |
| Recurring meetings           | Separate meeting occurrences             |
| Ambiguous candidates         | Conservative non-merge                   |
| Unmatched records            | Retained in unified output               |

## REST API

| Method | Endpoint                   | Responsibility                 |
| ------ | -------------------------- | ------------------------------ |
| GET    | /api/health                | Application health             |
| GET    | /api/meetings              | Unified meeting collection     |
| GET    | /api/meetings/{meeting_id} | Meeting details and provenance |
| GET    | /api/summary               | Reconciliation metrics         |

API responses are backed by structured Pydantic models.

Invalid meeting identifiers return HTTP 404.

Interactive API documentation is available through Swagger
at `/docs`.

## Frontend

The React application provides an operational view of
reconciliation results, including:

- Summary metrics and unified meeting records.
- Search and source-based filtering.
- Conflict filtering and source indicators.
- Interactive meeting details drawer.
- Field-level provenance and alternative values.
- Matching evidence and duplicate indicators.
- Data quality warnings and original source records.
- Loading and API error states.

TypeScript interfaces define the API data contract.
API communication is separated from presentation components.

The interface prioritizes efficient investigation of
reconciliation decisions and data quality issues.

## Docker Containerization

The application is containerized using a multi-stage Docker
build with Docker Compose orchestration.

### Deployment Architecture

```text
Stage 1: Frontend Builder
Node.js 24
    |
    +-- npm ci
    +-- TypeScript compilation
    +-- React production build
                |
                v
Stage 2: Application Runtime
Python 3.13
    |
    +-- Backend dependencies
    +-- FastAPI application
    +-- Source datasets
    +-- Compiled frontend assets
    +-- Non-root runtime user
                |
                v
Docker Compose
    |
    +-- Application health check
    +-- Localhost port binding
                |
                v
        localhost:8000
```

FastAPI serves both the REST API and compiled frontend within
a single runtime container, eliminating the requirement for
a separate Node.js runtime service.

The container configuration incorporates:

- Multi-stage build isolation.
- Lock-file-based frontend dependency installation.
- Explicit Python dependency versions.
- Build-context optimization through .dockerignore.
- Runtime execution under a non-root user.
- Application-level health checks.
- Loopback-restricted host port publishing.

The Docker image was successfully built and deployed locally.
Application startup, API accessibility, frontend rendering,
container logs, and health status were verified.

All automated backend tests were executed successfully inside
the Linux container.

## Testing and Quality Assurance

Run the automated test suite inside the running container:

```bash
docker compose exec event-sync python -m pytest -v -p no:cacheprovider
```

The test suite covers normalization, malformed input,
source-record preservation, duplicate detection, conflict
resolution, recurring meetings, missing timestamps,
timezone ambiguity, and REST API behavior.

### Validation Results

| Verification                         | Result     |
| ------------------------------------ | ---------- |
| Backend tests on Windows             | 15 passed  |
| Backend tests inside Linux container | 15 passed  |
| ESLint                               | Passed     |
| TypeScript compilation               | Passed     |
| Frontend production build            | Passed     |
| Docker multi-stage build             | Successful |
| Container deployment                 | Successful |
| Container health check               | Healthy    |
| API and dashboard verification       | Successful |

A non-blocking Starlette test-client deprecation warning
related to HTTPX was observed. All tests passed.

## Engineering Decisions and Trade-offs

### Storage Strategy

PostgreSQL was evaluated as a persistent storage option for
unified meeting records, source mappings, conflict history,
and synchronization metadata.

Given the static dataset and current implementation scope,
in-memory storage provides a simpler execution model without
introducing database provisioning, schema migrations, or
additional deployment dependencies.

For a production implementation requiring incremental
synchronization, historical tracking, concurrent updates,
or auditability, PostgreSQL would be the preferred persistence
layer.

The separation of business logic from application state
allows persistent storage to be introduced without
redesigning the core reconciliation pipeline.

### Data Processing

Pandas and NumPy were considered for normalization and
data transformation.

However, the primary complexity lies in nested record
structures, identity matching, field-level provenance,
and custom reconciliation policies rather than large-scale
numerical or tabular computation.

Native Python and Pydantic provide explicit, type-validated
processing with minimal dependency overhead.

For larger analytical workloads, Pandas, NumPy, or dedicated
data-processing frameworks could be introduced where justified
by measured performance requirements.

### Matching Strategy

A deterministic approach was selected over machine
learning-based entity resolution because the dataset does
not provide labeled examples for reliable model training
and evaluation.

Weighted rules provide transparent matching evidence,
predictable behavior, and straightforward regression testing.

A semantic or probabilistic matching layer could be introduced
when sufficient data and evaluation criteria are available.

### Deployment Architecture

A unified runtime container was selected instead of
independently deployed frontend and backend services.

For the current assessment, this reduces deployment
complexity and provides a reproducible startup process.

Independent deployment and scaling could be introduced
if application usage and operational requirements justify it.

## Assumptions and Known Limitations

- Matching requires the same recorded meeting date.
  Cross-date matches resulting from timezone differences
  are not currently resolved.
- Source identifiers are assumed to be unique within
  each dataset.
- Identity matching primarily relies on normalized
  names and email usernames.
- Matching weights and thresholds are heuristic.
- Duplicate detection focuses on Calendar records
  associated with the same CRM meeting.
- Equivalent descriptions may be conservatively
  identified as conflicts.
- Reconciliation results are recomputed at startup.
- Packaged dataset changes require rebuilding and
  restarting the container.
- Persistent storage, authentication, and authorization
  are not implemented.
- Automated frontend browser tests are not included.
- Docker base images use version-series tags rather
  than immutable digests.

## Production Considerations

For a production-scale implementation, the next priorities
would include:

- PostgreSQL persistence with source mappings and audit history.
- Incremental and idempotent synchronization.
- Indexed candidate generation for larger datasets.
- Configurable matching weights and reconciliation policies.
- Improved fuzzy identity and semantic matching.
- Explicit timezone configuration.
- Manual review of ambiguous reconciliation decisions.
- Pagination and server-side filtering.
- Structured logging, monitoring, and operational metrics.
- Automated frontend and end-to-end testing.
- Authentication and role-based access control.
- CI/CD integration and container security scanning.

These enhancements are intentionally deferred to keep
the current implementation focused on the core assessment
requirements.

## Local Development

For development without Docker, Python 3.13 and Node.js 24
are required.

Stop the Docker container before starting local services
on the same port.

### Backend

```bash
cd backend
python -m venv .venv
```

Activate the environment on Windows:

```cmd
.venv\Scripts\activate.bat
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install backend dependencies:

```bash
python -m pip install -r requirements.txt
```

### Frontend

```bash
cd ../frontend
npm ci
npm run build
```

### Start Application

```bash
cd ../backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The application is available at http://localhost:8000.

For frontend development with hot reload, run `npm run dev`
inside the frontend directory while the backend is running.

### Local Validation

Backend:

```bash
python -m pytest -v
```

Frontend:

```bash
npm run lint
npm run build
```

## AI-Assisted Development

AI assistance was incorporated into the engineering workflow
for technical exploration, architecture discussions,
implementation, edge-case analysis, and test generation.

The implementation was validated through incremental execution,
automated testing, and containerized deployment.

See [AI_COLLABORATION.md](AI_COLLABORATION.md) for further
details on the collaborative development approach.

## Time Spent

Approximately 3 hours of active development, covering requirement
analysis, technical planning, implementation, testing,
Docker containerization, deployment verification, and
documentation.
