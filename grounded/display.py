"""A `print` that breaks wide objects one field per line.

Snippet files import this in place of the builtin, outside the regions the pages show,
so pages can show plain `print(ticket)` and the recorded output stays readable.
Strings print as they are. Anything wider than 40 columns is split across lines.
"""

import builtins

from rich.pretty import pretty_repr


def print(*objects, sep=" ", end="\n", **kwargs):
    text = sep.join(o if isinstance(o, str) else pretty_repr(o, max_width=40, indent_size=2) for o in objects)
    builtins.print(text, end=end, **kwargs)
