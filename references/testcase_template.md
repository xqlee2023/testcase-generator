# Test Case Template Reference

## Standard Test Case Fields

| Field          | Description                       | Example                                |
|----------------|-----------------------------------|----------------------------------------|
| TestCaseID     | Unique identifier                 | TC-API-0001                            |
| Module         | Module or tag                     | pets                                   |
| Feature        | Feature or endpoint               | POST /api/pets                         |
| Title          | Test case title                   | Create pet - normal request            |
| Type           | Test case type                    | api_test / negative_test / security_test / performance_test / business_flow |
| Priority       | Smoke / P0 / P1 / P2 / P3        | P0                                     |
| Trace          | Traceability link                 | 接口: POST /api/pets           |
| Preconditions  | Setup conditions                  | API available, auth token ready        |
| TestData       | Structured test data              | Payload with valid pet fields          |
| Steps          | Step-by-step test procedure       | 1. Send POST to /api/pets with body    |
| ExpectedResult | Expected outcome                  | 201 Created, pet object returned       |
| Assertions     | Measurable assertions list        | ["status=201", "id not null"]         |
| Status         | Review status                     | 设计完成              |

## Test Case Type Classification

| Type               | When To Use                              | Source              |
|--------------------|------------------------------------------|---------------------|
| api_test           | Normal API request verification          | Swagger endpoint    |
| negative_test      | Error handling, invalid inputs           | Any source          |
| security_test      | OWASP scenarios (SQLi, XSS, auth, etc.)  | Swagger endpoint    |
| performance_test   | Response time, concurrency               | Swagger endpoint    |
| business_flow      | Cross-endpoint CRUD lifecycle            | CRUD flow detection |
| 功能测试 | Requirement functional verification      | Requirement doc     |
| funtional_test     | Requirement functional verification      | Requirement doc     |

## Requirement → Test Case Mapping Patterns

| Requirement Type  | Pattern                                    | Coverage Per Item |
|-------------------|--------------------------------------------|-------------------|
| CRUD operation    | Normal + Negative + Boundary              | 3-5 cases         |
| Business rule     | Valid input + Edge case + Exception       | 3-4 cases         |
| UI interaction    | Display + Operation + State change        | 2-3 cases         |
| Data validation   | Format + Length + Range + Required        | 4-6 cases         |
| Permission rule   | Authorized + Unauthorized + Expired       | 3 cases           |
| Status workflow   | Each status transition + Rollback         | N+1 cases         |

## Swagger → Test Case Mapping

For each detected resource with CRUD support:

| CRUD Phase  | HTTP Method | Example TC                    | Priority |
|-------------|-------------|-------------------------------|:--------:|
| Create      | POST        | Create resource with valid data | P0       |
| Query       | GET (list)  | List resources with filters   | P1       |
| Get         | GET (by id) | Get single resource by ID     | P1       |
| Update      | PUT/PATCH   | Update resource fields        | P0       |
| Delete      | DELETE      | Delete resource               | P0       |

For API chains (detected CRUD lifecycles):

| Chain Type         | Pattern                                    | Priority |
|--------------------|--------------------------------------------|:--------:|
| Single resource    | Create → Query → Get → Update → Delete  | P0       |
| Cross resource     | Auth → Resource1 → Resource2              | P0       |

## OWASP Security Test Mapping

| OWASP Scenario         | Priority | Typical Payload Example                    |
|------------------------|:--------:|--------------------------------------------|
| SQL Injection          | P0       | `' OR '1'='1`, `1; DROP TABLE users--`     |
| XSS                    | P1       | `<script>alert(1)</script>`                |
| Auth Bypass            | P0       | No token, expired token, forged token      |
| Sensitive Data Exposure| P1       | Plaintext password, unmasked ID number     |
| Rate Limiting          | P2       | 100 requests/min from same client          |

## Naming Conventions

- **Functional test**: TC-REQ-{NNNN} / TC-REQ-{NNNN}-N (negative)
- **API test**: TC-API-{NNNN} / TC-API-{NNNN}-N (negative) / TC-API-{NNNN}-A (auth) / TC-API-{NNNN}-B (boundary)
- **Security test**: TC-SEC-{NNNN}-{SC} (SC = injection, xss, auth, etc.)
- **Performance test**: TC-PERF-{NNNN} / TC-PERF-{NNNN}-C (concurrency)
- **Flow test**: TC-FLOW-{NNNN}
- **UI test**: TC-UI-{NNNN}

## Assertions Library

Common assertion patterns for API testing:

| Assertion                    | Example                                      |
|------------------------------|----------------------------------------------|
| Status code check            | `resp.status_code == 200`                    |
| Response schema validation   | `validate_schema(resp.json(), expected_schema)` |
| Business field check         | `resp.json()["success"] == True`             |
| Error message check          | `"invalid" in resp.json()["message"]`        |
| Response time check          | `resp.elapsed.total_seconds() < 0.5`         |
| Header check                 | `"X-Request-Id" in resp.headers`             |
| Array length check           | `len(resp.json()["items"]) > 0`              |
| Data type check              | `isinstance(resp.json()["id"], int)`         |

## Output Format Comparison

| Format | Best For                          | Priority Visible | Detail Level  |
|--------|-----------------------------------|:----------------:|:-------------:|
| Excel  | Review, handover, test management | Color-coded      | Full (13 cols)|
| XMind  | Planning, brainstorming, demo     | Grouped by level | Enriched      |

## Writing Good Test Steps

**Effective steps** are:
- Atomic (one action per step)
- Specific (include actual test data)
- Self-contained (don't assume tester knowledge)
- Verifiable (each step leads to an observable result)

**Example Structure:**
```
Precondition: 已注册账号 user1 / password123
Step 1: 访问登录页面 http://example.com/login
Step 2: 输入用户名 "user1"
Step 3: 输入密码 "password123"
Step 4: 点击「登录」按钮
Expected: 跳转到首页，右上角显示用户头像和用户名 "user1"
```
