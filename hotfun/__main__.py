import os
import sys

# jeden wątek bibliotek numerycznych na proces (równoległość daje wiele procesów);
# musi być ustawione przed importem numpy
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
from multiprocessing import freeze_support

from .cli import main

if __name__ == "__main__":
    freeze_support()
    sys.exit(main())
