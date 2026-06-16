# API Test Automation Guide (pytest)

## Overview

When the user requests automated test generation from a Swagger/OpenAPI spec,
use the `generate_testcases.py --swagger <spec> --output <dir> --auto-pytest` command.

This generates a proper pytest project structure:

```
output_dir/
  conftest.py          # Session, auth token, headers, base URL fixtures
  test_<tag1>.py       # Tests grouped by OpenAPI tag
  test_<tag2>.py
  utils.py             # Helper functions (load test data, schema validation)
  requirements.txt     # Python dependencies
```

## Test Structure

Each test file follows this structure:

```python
class TestModuleName:
    """Test suite for {tag} endpoints."""

    def test_endpoint_name(self, session, base_url, headers):
        """Test: {summary}"""
        resp = session.get(f"{base_url}/path/{param}", headers=headers)
        assert resp.status_code in (200, 201, 204)
```

## Fixtures Available

| Fixture     | Scope    | Description                                  |
|------------|---------|-----------------------------------------------|
| base_url    | session  | Base URL from OpenAPI servers or override        |
| session     | session  | requests.Session with default headers          |
| auth_token  | session  | Obtain authentication token (placeholder - needs impl)     |
| headers     | function | Request headers with Authorization token         |

## Customization Points

After generation, these places typically need project-specific logic:

### 1. Authentication (conftest.py)
Replace the placeholder auth fixture with real login flow.

### 2. Test Data
Create JSON test data files and use `load_test_data()` from utils.py.

### 3. Request Bodies
The generated tests include `# TODO: Add request body` comments where request bodies
are needed - fill these in with actual JSON payloads.

## Running Tests

```bash
cd tests/
pip install -r requirements.txt
pytest -v --html=report.html
```

## Best Practices for Auto-generated Tests

- Override `auth_token` fixture with real credentials
- Add `@pytest.mark.smoke` / `@pytest.mark.p0` markers for priority filtering
- Fill in request bodies with realistic test data
- Add `@pytest.mark.parametrize` for parameterized boundary tests
- Run `pytest -m smoke --html=smoke_report.html` for smoke test runs
