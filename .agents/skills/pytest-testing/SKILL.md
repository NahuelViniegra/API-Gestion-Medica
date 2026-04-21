---
name: pytest-testing
description: Best practices for creating robust and efficient tests using pytest, specifically tailored for FastAPI applications. Use this skill when asked to write tests, configure pytest, or mock dependencies.
---

# Pytest Testing Skill

## General Guidelines
- Use the `pytest` framework for all testing.
- Place tests in a `tests` directory at the root of the project.
- Name test files with the prefix `test_` (e.g., `test_users.py`, `test_services.py`).
- Name test functions with the prefix `test_`.
- Group related tests logically into classes or modules.
- Use the Arrange-Act-Assert (AAA) pattern for test structure.

## FastAPI Specifics
- Use `fastapi.testclient.TestClient` for integration testing of API endpoints.
- Ensure that the application state is isolated between tests (e.g., use fresh database sessions or mock out databases entirely).
- Override dependencies using `app.dependency_overrides` when testing endpoints that rely on external services, databases, or specific configurations.

## Fixtures
- Use pytest fixtures to set up the test environment, initialize clients, and provide mock data.
- Keep fixtures focused and modular.
- Use the `conftest.py` file to define shared fixtures across multiple test files.
- Be mindful of fixture scope (e.g., `function`, `module`, `session`) to optimize test execution time. Usually, a fresh database transaction per `function` is preferred.

## Mocking and Patching
- Use `unittest.mock` (or `pytest-mock` if available) to isolate components and avoid side effects.
- Mock external API calls, database connections, and complex internal calculations.
- Use descriptive names for mock objects.

## Assertions
- Make clear and specific assertions.
- Test for both expected successes (happy paths) and expected failures (error handling, invalid input).
- Assert on HTTP status codes, response data structures, and specific error messages when testing API endpoints.

## Example API Test

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app

# Usually this client is provided via a fixture in conftest.py
client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}
```
