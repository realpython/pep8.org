section: imports
title: In practice
---
You rarely need to sort imports by hand. Ruff's ``I`` rules (or isort) group
standard library, third-party and local imports exactly as described here,
and can fix the order automatically with ``ruff check --fix``.

When you're deciding how to reference your own modules, Real Python's guide to
`absolute vs relative imports <https://realpython.com/absolute-vs-relative-python-imports/>`__ walks
through the trade-offs. For how imports actually get resolved, see `the Python
import system <https://realpython.com/python-import/>`__.
