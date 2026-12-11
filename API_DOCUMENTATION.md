# REST API Documentation

## Production OpenAPI Directory & Endpoints

### Base URL
- Local Development: `http://localhost:8000/api/v1`
- Swagger UI Documentation: `http://localhost:8000/docs`
- ReDoc Documentation: `http://localhost:8000/redoc`

---

## 1. Authentication Endpoints (`/auth`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/auth/register` | User registration with hashed passwords |
| `POST` | `/auth/login` | Returns JWT Access Token (`bearer`) |
| `POST` | `/auth/forgot-password` | Initiates password reset procedure |
| `POST` | `/auth/reset-password` | Validates token and updates password |

---

## 2. Research Paper Management (`/papers`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/papers/upload` | Drag-and-drop multiple PDF upload & PyPDF auto-metadata extraction |
| `GET` | `/papers` | Searchable, paginated list of papers with year filters |
| `GET` | `/papers/{id}` | Detailed metadata & PyMuPDF 14-section structured JSON |
| `PUT` | `/papers/{id}` | Edit title, authors, abstract, journal, DOI |
| `DELETE` | `/papers/{id}` | Deletes paper record and disk PDF file |
| `POST` | `/papers/{id}/ai-analyze` | Triggers async OpenAI 17-field AI analysis |
| `GET` | `/papers/{id}/ai-analysis` | Retrieves cached AI research report |

---

## 3. Reusable Structured Prompting Framework (`/prompts`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/prompts` | Catalog listing registered prompt classes & template signatures |
| `POST` | `/prompts/execute` | Executes an independent prompt class with schema validation & telemetry |
| `POST` | `/prompts/chain` | Executes a multi-prompt chaining pipeline |

---

## 4. Research Copilot Chat (`/chat`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/chat/sessions` | Create a new research chat session linked to a paper |
| `GET` | `/chat/sessions` | List user chat sessions |
| `GET` | `/chat/sessions/{id}/messages` | Get message history thread |
| `POST` | `/chat/sessions/{id}/send` | Send query & get AI response with source paper citations |
| `DELETE` | `/chat/sessions/{id}` | Delete chat session |

---

## 5. Multi-Paper Comparison Engine (`/comparison`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/comparison/matrix` | Generates side-by-side 14-dimension comparative matrix |
| `POST` | `/comparison/export/csv` | Exports comparative matrix as downloadable CSV |

---

## 6. Literature Review Generator (`/review`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/review/generate` | Synthesizes 8-section manuscript with IEEE/APA/BibTeX/MLA formatting |
| `POST` | `/review/export/docx` | Streams publication-quality `.docx` Word manuscript |
| `POST` | `/review/export/markdown` | Streams `.md` file |

---

## 7. Intelligent Gap Detection (`/gaps`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/gaps/analyze` | Returns structured JSON research gap report, thesis topics, and publication targets |
| `POST` | `/gaps/export` | Streams `research_gap_analysis.json` file |

---

## 8. Literature Analytics Dashboard (`/analytics`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/analytics/dashboard` | Real-time literature metrics, domain pie distribution, and heatmap matrix |
| `GET` | `/analytics/export` | Streams dashboard analytics JSON report |

---

## 9. Universal Multi-Format Export Center (`/export`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/export/single` | Exports single paper in PDF, DOCX, Markdown, CSV, JSON, BibTeX, or RIS format |
| `POST` | `/export/batch` | Batch exports multiple papers in requested format |

---

## 10. System Health (`/health`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Production status, DB connectivity, and uptime telemetry |
