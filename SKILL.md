---
name: testcase-generator
description: >
  Generate comprehensive functional and API test cases from requirement
  documents and Swagger/OpenAPI specs. Classifies test cases by priority
  (Smoke/P0/P1/P2/P3) and exports to Excel (.xlsx) or XMind (.xmind)
  format. Can also generate pytest-based automation test code from
  API specs. Detects CRUD flows and API dependency chains, generates
  OWASP security test cases (SQL injection, XSS, auth bypass, sensitive
  data exposure, rate limiting), performance test scenarios, and
  coverage gap analysis. Use when the user asks to create test cases,
  write test plans, design test scenarios, generate API tests from
  OpenAPI specs, export test cases to Excel or XMind, or create pytest
  automation tests from API documentation.
---

# Test Case Generator

Generate functional and API test cases from requirements or Swagger specs,
exporting to Excel, XMind, or pytest automation code.

## Quick Start

### From requirement document to Excel
```bash
cd /path/to/this/skill/scripts
python3 generate_testcases.py --requirement requirements.md --output testcases.xlsx
```

### From Swagger/OpenAPI spec to XMind
```bash
python3 generate_testcases.py --swagger api-spec.json --output api-cases.xmind
```

### Generate Java + TestNG + RestAssured automation
```bash
python3 generate_testcases.py --swagger openapi.yaml --output java-tests/ --lang java
```

### Export Swagger to Postman Collection
```bash
python3 to_postman.py api-spec.json postman_collection.json
```

### Generate HTML test report from existing test cases
```bash
python3 to_html.py testcases.json report.html --title "Sprint 25 Report"
```

### Batch process multiple Swagger specs
```bash
python3 generate_testcases.py --swagger specs/petstore.json --output batch-report.xlsx --batch '*.json'
```

### Generate pytest automation from API spec
```bash
python3 generate_testcases.py --swagger openapi.yaml --output tests/ --auto-pytest
```

## Workflow

### Step 1: Choose Source

| Source Type            | File Formats             | Flag              |
|------------------------|--------------------------|-------------------|
| Requirement document   | .md, .txt                | `--requirement`   |
| Swagger/OpenAPI spec   | .json, .yaml, .yml       | `--swagger`       |

### Step 2: Choose Output

| Output Format           | Extension  | Flag                 | When To Use                              |
|-------------------------|------------|----------------------|------------------------------------------|
| Excel (.xlsx)           | .xlsx      | `--format excel`     | Review, handover, test management        |
| Excel + Traceability    | .xlsx      | `--format excel`     | Auto-includes second sheet with trace matrix |
| XMind (.xmind)          | .xmind     | `--format xmind`     | Planning, brainstorming, demo            |
| HTML Report             | .html      | `--format html`      | Review dashboard, CI/CD artifact         |
| Postman Collection      | .json      | `to_postman.py`      | API debugging, manual testing, team sharing |
| pytest auto tests       | .py files  | `--auto-pytest`      | Python API automation                    |
| Java auto tests         | .java      | `--lang java`        | Java/Spring API automation               |
| Batch multiple specs    | depend     | `--batch "*.json"`   | Bulk process entire API cluster          |

### Step 3: Run the generator

See examples above. The script will parse the source, generate test cases,
classify priorities, and output to the chosen format.

## Scripts Reference

All scripts are in `scripts/`. They can be run standalone or imported as Python modules.

### Main entry: `generate_testcases.py`

Orchestrates the full pipeline. See `--help` for all options.

```bash
# Functional test cases from requirements
python3 generate_testcases.py --requirement docs/req.md --output cases.xlsx

# API test cases from Swagger (with OWASP, performance, chain tests)
python3 generate_testcases.py --swagger api/swagger.json --output api-cases.xmind

# API automation with pytest (outputs Python test files)
python3 generate_testcases.py --swagger api/spec.yaml --output auto-tests/ --auto-pytest

# Export test cases as JSON for debugging
python3 generate_testcases.py --requirement req.md --output cases.xlsx --output-json
```

### `parse_swagger.py`

Enhanced parser with API intelligence. Detects:
- CRUD flow per resource
- API dependency chains (auth -> protected endpoints)
- Business module grouping
- Auth endpoint identification

```bash
python3 parse_swagger.py api-spec.json --json
python3 parse_swagger.py api-spec.yaml --tags="users,auth" --json
```

See `references/coverage_guide.md` for CRUD flow analysis details.

### Other scripts

See the original SKILL.md sections for `parse_requirement.py`, `to_excel.py`, `to_xmind.py`.

## Test Case Generation Logic

---

## COVERAGE STRATEGY (NO LEAKAGE)

When generating test cases (manually or extending auto-generated results), you MUST ensure coverage across all dimensions:

### Functional
- Happy path - normal flow works end-to-end
- Business rules - each business rule has a verification case
- Workflow transitions - state changes are covered
- Data-driven - different data combinations produce correct results

### API (when Swagger is provided)
- CRUD lifecycle - Create / Read / Update / Delete for each resource
- Request validation - required/optional params, format, limits
- Response validation - status codes, headers, body structure
- Schema validation - response fields match the spec

### Negative
- Invalid input - wrong format, out of range, bad type
- Missing fields - each required field missing individually
- Auth failure - no token, wrong token, expired token
- Permission failure - insufficient role/scopes

### Boundary
- Min/max values for numeric fields
- Empty/null values for optional fields
- Large payload / long strings
- Page size limits for list endpoints

### Security (OWASP Top 10)
- SQL injection
- XSS
- Auth bypass
- Sensitive data exposure
- Rate limiting

### Performance
- Response time (P50/P95/P99)
- Concurrency
- Throughput

---

## TEST DESIGN RULES

Each test case MUST include:

| Field          | Required | Description                             |
|----------------|:--------:|-----------------------------------------|
| TestCaseID     | YES      | Unique ID per convention                |
| Module         | YES      | Functional module or API tag            |
| Feature        | YES      | Feature name or endpoint                |
| Title          | YES      | Clear, one-sentence description         |
| Type           | YES      | See Type classification below           |
| Priority       | YES      | Smoke / P0 / P1 / P2 / P3              |
| Trace          | YES      | Link to requirement or endpoint         |
| Preconditions  | YES      | What must be true before testing        |
| TestData       | YES      | Input values or payload                 |
| Steps          | YES      | Numbered, atomic steps                  |
| ExpectedResult | YES      | Specific, measurable outcome            |
| Assertions     | YES      | Programmatic check conditions           |
| Status         | RECOMMENDED | 设计完成 / 待审核 / 已通过 |

### Type Classification

| Type             | When To Use                                  |
|------------------|----------------------------------------------|
| api_test         | Normal API request/response verification     |
| negative_test    | Error handling, invalid input scenarios      |
| security_test    | OWASP scenarios (SQLi, XSS, auth, etc.)      |
| performance_test | Response time, concurrency, throughput       |
| business_flow    | Cross-endpoint CRUD lifecycles               |
| 功能测试 | Requirement business logic verification      |
| ui_test          | UI display, interaction, layout verification |
| 兼容性测试 | Browser, device, platform compatibility      |

### Priority Rules

| Priority | Meaning                 | Must-pass before release? | Automate?        |
|----------|-------------------------|:-------------------------:|:----------------:|
| Smoke    | Core flow gate          | YES, blocks everything    | MUST             |
| P0       | Critical feature        | YES                       | MUST             |
| P1       | High impact             | Should                    | Should           |
| P2       | Normal / edge case      | Can defer                 | Nice to have     |
| P3       | Minor / rare scenario   | Optional                  | Rarely           |

---

## HARD RULES

- **NO hallucination**: Never generate test cases for endpoints, features, or schemas that are not in the actual source. If the source is incomplete, note the gap — don't fabricate coverage.
- **Traceability**: Every test case MUST have a `Trace` field linking back to the specific requirement or endpoint it came from.
- **Coverage completeness**: Do not stop at one case per item. Each requirement/endpoint needs at minimum: 1 positive + 1 negative case. CRUD endpoints need the full lifecycle.
- **Measurable assertions**: Every `ExpectedResult` must be verifiable. Avoid vague outcomes like "系统正常" — specify what "normal" means (status code, response body, no errors).
- **No explanation in output**: When generating test cases, output the test cases only (Excel/XMind/JSON). Do not include commentary, analysis text, or disclaimers in the deliverable.
- **Automation readiness**: For API test cases, structure the `Steps` and `TestData` so they can be directly translated into automated test code.

---

## OUTPUT CONTRACT

When generating structured test cases as JSON, follow this schema:

```json
{
  "summary": {
    "source_type": "prd|swagger",
    "total_cases": 0,
    "risk_level": "High|Medium|Low"
  },
  "testcases": [
    {
      "id": "TC-001",
      "module": "",
      "feature": "",
      "title": "",
      "type": "api_test|negative_test|security_test|performance_test|business_flow",
      "priority": "Smoke|P0|P1|P2|P3",
      "trace": "",
      "preconditions": "",
      "steps": [],
      "test_data": {},
      "expected_result": "",
      "assertions": [],
      "status": "设计完成"
    }
  ]
}
```

---


### Functional test cases (from requirements)

For each requirement item, the generator creates:
1. **Positive test case** - Normal flow verification
2. **Negative test case** - Exception handling (for functional items)

Test case schema now includes:
- `Trace` - Traceability to requirement document section
- `TestData` - Structured test data hints
- `Assertions` - Measurable assertion list
- `Type` - Specific test type (api_test, negative_test, security_test, performance_test, business_flow)

### API test cases (from Swagger/OpenAPI)

For each endpoint, the generator creates:
1. **Positive test case** - Normal request with valid parameters
2. **Negative test case** - Error handling with invalid inputs
3. **Auth test case** - Permission/authorization (if security defined)
4. **Boundary test case** - Parameter boundary values (for numeric params)

### CRUD Flow & API Chain Detection

`parse_swagger.py` analyzes endpoints to detect:

- **Resource grouping**: Groups endpoints by extracted resource name (e.g., `/api/v1/users/{id}` -> `users`)
- **CRUD lifecycle**: Detects POST/GET/PUT/DELETE patterns per resource, reports missing operations
- **Auth dependency**: Identifies auth endpoints and links them to protected endpoints
- **API chain generation**: Builds sequenced flows like `Login -> Create resource -> Query -> Update -> Delete`
- **Coverage score**: Computes coverage percentage and identifies gaps

When processing a Swagger spec, the generator uses this intelligence to create:
- API chain test cases: end-to-end CRUD lifecycle scenarios
- Cross-resource flow: auth + multi-resource interaction

### OWASP Security Test Generation

For each Swagger endpoint, generates security test cases:

| Scenario               | Priority | Description                              |
|------------------------|----------|------------------------------------------|
| SQL Injection          | P0       | SQL injection payloads in input fields   |
| XSS                    | P1       | Cross-site scripting payloads            |
| Auth Bypass            | P0       | Missing/invalid/expired token scenarios  |
| Sensitive Data Exposure| P1       | Password/ID card/credit card data checks  |
| Rate Limiting          | P2       | High-frequency request throttling         |

### Performance Test Scenarios

Generates for first 5 endpoints:
- **Response time verification**: P50/P95/P99 latency targets
- **Concurrency test**: Multi-user concurrent request scenarios

### Coverage Analysis

After generation, reports:
- Coverage by test type (api_test, negative_test, security_test, etc.)
- Coverage by priority level (Smoke, P0, P1, P2, P3)
- Risk level assessment (Low / Medium / High based on total cases and P0 count)
- Gap detection: missing CRUD operations per resource

### Priority classification

Uses keyword-based heuristic classification:

| Priority | Heuristic Keywords                                       |
|----------|----------------------------------------------------------|
| Smoke    | login, register, core, main flow, pay, 冒烟             |
| P0       | create, delete, search, submit, approve, export, import  |
| P1       | list, pagination, filter, sort, detail, batch, upload    |
| P2       | message, style, UI, display, validate, check, boundary   |
| P3       | compatibility, performance, security, exception          |

### Pytest automation test structure

When `--auto-pytest` is used with `--swagger`, generates:

```
output_dir/
  conftest.py          - Shared fixtures (session, auth, headers)
  test_<tag1>.py       - Tests grouped by OpenAPI tag
  test_<tag2>.py
  utils.py             - Helpers (test data loading, schema validation)
  requirements.txt     - Python dependencies
```

## Enhanced Test Case Schema

Each test case now includes the following fields:

| Field          | Description                       | Example                                |
|----------------|-----------------------------------|----------------------------------------|
| TestCaseID     | Unique identifier                 | TC-API-0001                            |
| Module         | Module or tag                     | pets                                   |
| Feature        | Feature or endpoint               | POST /api/pets                         |
| Title          | Test case title                   | Create pet - normal request            |
| Type           | Test case type                    | api_test / negative_test / security_test |
| Priority       | Smoke / P0 / P1 / P2 / P3        | P0                                     |
| Trace          | Traceability                      | 接口: POST /api/pets                   |
| Preconditions  | Setup conditions                  | API available, auth token ready        |
| TestData       | Structured test data              | Payload with valid pet fields          |
| Steps          | Test procedure                    | 1. Send POST to /api/pets with body    |
| ExpectedResult | Expected outcome                  | 201 Created, pet object returned       |
| Assertions     | Measurable assertions list        | ["status=201", "id not null"]          |
| Status         | Review status                     | 设计完成                               |



## New Features

### Postman Collection Export

Export any Swagger/OpenAPI spec directly to Postman Collection v2.1:

Features:
- **Folder organization**: Endpoints grouped by OpenAPI tag into Postman folders
- **Auth pre-configured**: Bearer token or API key auth auto-configured (uses `{{auth_token}}` variable)
- **Smart URL construction**: Path parameters converted to Postman `:param` format
- **Example payloads**: Request body examples generated from schema (handles nested objects, arrays, enums)
- **Collection variables**: `{{base_url}}` and `{{auth_token}}` variables auto-generated

```bash
python3 to_postman.py api-spec.json collection.json
# Import collection.json into Postman
```

### HTML Test Report

Generate a standalone, self-contained HTML report with:

- **Dashboard cards**: Total cases, modules, risk level, timestamp
- **Coverage bars**: Visual distribution by test type and priority (percentage bars)
- **Search & filter**: Real-time search across all fields + type/priority dropdown filtering
- **Full detail table**: All 13 fields with scroll, hover highlight, and cell detail view
- **No dependencies**: Single HTML file, embedded CSS + JS, works offline

```bash
# From JSON
python3 to_html.py testcases.json report.html --title "My Report"

# From Swagger directly (via JSON export)
python3 generate_testcases.py --swagger api.json --output-cases.json
python3 to_html.py cases.json report.html
```

### Smart Test Data Generation

`generate_testcases.py` now generates realistic test data from Swagger schemas:

- Extracts field types, formats, enums, examples, and defaults from each endpoint's schema
- Generates context-aware test data (e.g., `email` format -> `user@example.com`, `uri` -> `https://example.com`)
- Handles nested objects, arrays, and `$ref` references
- Populates the `TestData` field with actual values instead of placeholder text
- Applies to both functional (from requirement text) and API (from schema) test cases

### Java + TestNG + RestAssured Automation

Generate Java-based API automation tests from Swagger specs:

```bash
python3 generate_testcases.py --swagger api.yaml --output java-tests/ --lang java
```

Generated project structure:

```
java-tests/
  pom.xml                          - Maven build with TestNG + RestAssured + Gson
  testng.xml                       - TestNG suite configuration
  src/test/java/com/api/tests/
    BaseTest.java                  - Shared setup (base URL, logging, auth placeholder)
    <pkg>/<Tag>Test.java           - Test class per OpenAPI tag
  src/test/resources/
    api-test.properties            - Configuration file
```

### Batch Processing

Process multiple Swagger specs in one run:

```bash
# Single pattern
python3 generate_testcases.py --swagger ./specs --batch '*.json'

# Multiple patterns
python3 generate_testcases.py --swagger ./specs --batch '*.json' '*.yaml'

# All results merged into one output
```

Results from all specs are merged into a single test case set and exported as one file.

### Traceability Matrix in Excel

When generating Excel output, the workbook now includes a second sheet:

**Sheet 1: '测试用例'** - All test cases with full 13-column schema

**Sheet 2: '追溯矩阵'** - Traceability matrix showing:
- Each trace source (requirement or endpoint) -> corresponding test case IDs
- Case count per source
- Priority distribution
- Type distribution
- Coverage completeness assessment (高/中/低)

This enables impact analysis: when a requirement changes, you can immediately see which test cases are affected.

### Updated Scripts Reference

| Script                  | Purpose                          | Typical Use                     |
|-------------------------|----------------------------------|---------------------------------|
| `generate_testcases.py` | Main test case generator          | `--swagger spec.json --output cases.xlsx` |
| `to_postman.py`         | Export Swagger to Postman         | Swagger -> Postman Collection   |
| `to_html.py`            | Generate HTML test report         | testcases.json -> report.html   |
| `to_excel.py`           | Excel export with traceability    | Standalone Excel generation     |
| `to_xmind.py`           | XMind mind map export             | Brainstorming / planning        |

## Reference Documents

- **[testcase_template.md](references/testcase_template.md)**: Standard test case fields, naming conventions, writing guidelines
- **[priority_guidelines.md](references/priority_guidelines.md)**: Detailed priority definitions, classification criteria, examples
- **[automation_guide.md](references/automation_guide.md)**: Pytest automation structure, fixture reference, customization guide

Read these when you need detailed guidance on test case structure,
priority rules, or pytest automation customization.

## Dependencies

| Library    | Needed For                  | Installed?          |
|------------|-----------------------------|---------------------|
| openpyxl   | Excel (.xlsx) export        | Check with workspace dependencies |
| pyyaml     | YAML Swagger spec parsing   | pip install pyyaml  |
| json       | JSON parsing (built-in)     | Always available    |

The workspace runtime has `openpyxl` bundled. For YAML specs, install
pyyaml if needed: `pip install pyyaml`.
