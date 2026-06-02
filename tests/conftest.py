import os

# Tests always run against deterministic mock backends with auth off.
os.environ.setdefault("NORTHSTAR_MODE", "mock")
os.environ.setdefault("AUTH_ENABLED", "false")
os.environ.setdefault("AUDIT_LOG_PATH", ".northstar_data/test_audit.log")
