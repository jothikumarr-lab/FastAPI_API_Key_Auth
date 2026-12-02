FASTAPI API KEY AUTHENTICATION ASSIGNMENT

No Gemini credits are needed. MockLLMClient returns a local sample response.

WINDOWS / VS CODE SETUP
1. python -m venv venv
2. .\venv\Scripts\Activate
3. pip install -r requirements.txt
4. uvicorn app:app --reload
5. Open http://127.0.0.1:8000/docs

DEMO KEYS
Alice: demo-user1-key-change-me
Bob:   demo-user2-key-change-me

Try:
GET /health                         -> public, no key
GET /sessions/demo                  -> protected
POST /chat                          -> protected
GET /admin/request-counts            -> protected

For protected endpoints, add header:
x-api-key: demo-user1-key-change-me

EXPECTED:
No key -> 401
Wrong key -> 403
Valid key -> 200

TEST:
pytest -v
pytest --cov=app --cov-report=term-missing

GIT FEATURE BRANCH:
git init
git switch -c feature/api-key-auth-tests
git add .
git commit -m "Add API key authentication and tests"

TASK 1 NOTES
- verify_api_key reads x-api-key.
- Missing key returns 401; invalid key returns 403.
- SHA-256 hashes, not raw keys, are stored in the database.
- secrets.compare_digest compares the hashes in constant time.
- The authenticated user's request counter increments for each accepted key.
- /health is public; chat and session routes require a valid key.

TASK 2 NOTES
- TestClient tests the API without running a live server.
- conftest.py provides reusable database, LLM, client and header fixtures.
- dependency_overrides replaces the LLM and database for tests.
- pytest-cov reports code coverage.

SECURITY
.env contains local demo secrets and is excluded by .gitignore.
Never commit real keys. Production should use a persistent database and
proper secret management. The classroom database in this project is in-memory.
