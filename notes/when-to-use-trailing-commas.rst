section: when-to-use-trailing-commas
title: In practice
---
Black and Ruff treat a trailing comma as a signal. If it's there, they keep
the collection exploded one item per line. The one-element case is the real
gotcha: ``(1)`` is just ``1``, while ``(1,)`` is a tuple. Real Python's tuple tutorial covers
`single-item tuples <https://realpython.com/python-tuple/#creating-tuples-through-literals>`__.
