"""The standard way to log a failure and carry on."""

import logging
from contextlib import contextmanager
from typing import Callable, Iterator


@contextmanager
def log_errors(
    message: str,
    *args: object,
    exceptions: type[Exception] | tuple[type[Exception], ...] = Exception,
    level: int = logging.ERROR,
    when: Callable[[Exception], bool] | None = None,
    on_error: Callable[[], object] | None = None,
) -> Iterator[None]:
    """Log a failure in the block with its traceback, then continue.

    message and args are passed to logging. Only `exceptions` are caught, and
    if `when` is given, only those it returns True for; anything else
    propagates. on_error runs after logging, e.g. to tell the user. To keep a
    fallback value, assign it before the block.
    """
    try:
        yield
    except exceptions as e:
        if when and not when(e):
            raise
        logging.log(level, message, *args, exc_info=True)
        if on_error:
            on_error()
