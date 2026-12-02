# Recipe service tests

From the Barflow project root, with the virtual environment activated:

```bash
python -B -m unittest discover -s src/services/recipes/tests -t . -v
```

No running services, login token, `.env`, or cloud database are needed.
The suite uses Python's built-in unittest runner. It needs the application's
existing dependencies: FastAPI, HTTPX, Pydantic and SQLAlchemy.

- `test_schemas.py`: field limits, whitespace, duplicates and response data.
- `test_routes.py`: real routes, service logic and DAO, authentication format,
  Swagger security, filters, updates, inventory validation and error handling.
- `test_inventory_client.py`: HTTP request path, token forwarding and response
  parsing through HTTPX MockTransport. No real HTTP requests are sent.
- `test_dao.py`: rollback after flushed database changes and empty filters.
- `helpers.py`: fresh test data and a new in-memory SQLite database per test.

The real app lifespan and database-session dependency run with the engine
replaced before startup. The live database is never used. The inventory call
is simulated in endpoint tests; client tests use an in-memory HTTP transport.
The fake token is not a JWT and never leaves the test process. Gateway token
signature verification remains the gateway's responsibility and is not tested here.

SQLite does not reproduce all MariaDB behavior (for example numeric storage
and column-length enforcement); schema validation is tested separately.
These tests do not certify the Docker deployment or live service connectivity.

The repository's global pytest configuration currently requires login-only
coverage. The unittest command above avoids that unrelated requirement.
