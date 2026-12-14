#!/usr/bin/env python3
"""Console encoding helpers for aws-ppt-master CLI scripts."""

from __future__ import annotations

import io
import sys
from typing import TextIO

from workflow_transcript import install_auto_transcript


def _reconfigure_stream(stream: TextIO) -> TextIO:
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
        return stream
    except AttributeError:
        buffer = getattr(stream, "buffer", None)
        if buffer is None:
            return stream
        return io.TextIOWrapper(buffer, encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return stream


def read_utf8_stdin() -> str:
    """Read redirected stdin as strict UTF-8 without altering interactive streams."""
    stream = sys.stdin
    if stream is None:
        raise OSError("standard input is unavailable")
    is_tty = False
    isatty = getattr(stream, "isatty", None)
    if callable(isatty):
        try:
            is_tty = bool(isatty())
        except (OSError, ValueError):
            is_tty = False
    reconfigure = getattr(stream, "reconfigure", None)
    if not is_tty and callable(reconfigure):
        try:
            reconfigure(encoding="utf-8", errors="strict")
        except (OSError, ValueError):
            pass
    return stream.read()


def configure_utf8_stdio() -> None:
    """Configure CLI streams and enable project-scoped output recording."""
    sys.stdout = _reconfigure_stream(sys.stdout)
    sys.stderr = _reconfigure_stream(sys.stderr)
    install_auto_transcript()
