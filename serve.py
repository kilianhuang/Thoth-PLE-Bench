# Copyright 2026 Thoth Contributors
# Licensed under the Apache License, Version 2.0

"""PLE-Bench WebSocket server entrypoint for Thoth."""

from __future__ import annotations

import taskbridge
from thoth_ple.harness import run_thoth_ple

if __name__ == "__main__":
    taskbridge.run(run_thoth_ple)
