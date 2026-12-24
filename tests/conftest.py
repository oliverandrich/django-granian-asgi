from contextlib import ExitStack
from itertools import count

import pytest

from tests.terminal import Terminal


@pytest.fixture
def start(tmp_path):
    numbers = count()
    with ExitStack() as stack:

        def start(*arguments, **options):
            terminal = Terminal(tmp_path / f"project{next(numbers)}", *arguments, **options)
            stack.callback(terminal.close)
            return terminal

        yield start
