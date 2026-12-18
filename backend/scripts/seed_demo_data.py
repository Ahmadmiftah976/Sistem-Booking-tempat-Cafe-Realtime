"""Run the repeatable demonstration data seed against DATABASE_URL."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data_access.seed import main


if __name__ == "__main__":
    main()
