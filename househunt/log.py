from __future__ import annotations

import sys
import time

FAILURES: list[str] = []
_START = time.time()


def log(source: str, msg: str, error: bool = False) -> None:
    stamp = f"{int(time.time() - _START):>4}s"
    if error:
        FAILURES.append(f"[{source}] {msg}")
        print(f"{stamp} !!! [{source}] {msg}", file=sys.stderr, flush=True)
    else:
        print(f"{stamp}     [{source}] {msg}", file=sys.stderr, flush=True)
