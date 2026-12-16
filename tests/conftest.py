import os
import tempfile

os.environ.setdefault("AURORA_VAR_DIR", tempfile.mkdtemp(prefix="aurora-test-"))
