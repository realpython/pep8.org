section: maximum-line-length
title: In practice
---
Most modern projects let a formatter enforce line length. Black and Ruff's
formatter default to **88 characters**, a deliberate step past PEP 8's 79
that still fits side-by-side diffs. If you adopt one, set your linter's limit
to match so the two tools don't argue.

Real Python's Ruff tutorial shows `formatting code with Ruff
<https://realpython.com/ruff-python/#formatting-your-python-code>`__, and the PEP 8 guide has worked
examples of `breaking long lines <https://realpython.com/python-pep8/#maximum-line-length-and-line-breaking>`__
inside parentheses instead of with backslashes.
