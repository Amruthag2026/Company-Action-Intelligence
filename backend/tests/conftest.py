import os, tempfile
# Use a throw-away database for tests (must be set before the app is imported)
_db = os.path.join(tempfile.gettempdir(), "cai_test.db")
if os.path.exists(_db): os.remove(_db)
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["LLM_API_KEY"] = ""
os.environ["API_KEY"] = "testkey"

import pytest
from app import ratelimit

@pytest.fixture(autouse=True)
def _reset_rate_limit():
    ratelimit.reset(); yield
