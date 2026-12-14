section: programming-recommendations
title: In practice
---
Many of the rules in this section are bugs in disguise, not just style.
Comparing to ``None`` with ``==``, a bare ``except:``, or catching too much
in a ``try`` block can hide real errors. Linters flag all of these, so turn
the ``E7`` rules on even if you ignore cosmetic ones.

Real Python goes deeper on the most common ones:

- `is vs == <https://realpython.com/python-is-identity-vs-equality/>`__, and why ``None`` checks use ``is``
- `lambdas vs regular functions <https://realpython.com/python-lambda/#python-lambda-and-regular-functions>`__
- `Python exceptions <https://realpython.com/python-exceptions/>`__ and `exception chaining with raise from
  <https://realpython.com/python-raise-exception/#chaining-exceptions-with-the-from-clause>`__
- `context managers and the with statement <https://realpython.com/python-with-statement/>`__
- `isinstance() vs type() <https://realpython.com/what-does-isinstance-do-in-python/#how-does-isinstance-differ-from-type>`__
- `truthy and falsy values <https://realpython.com/python-boolean/#python-boolean-testing>`__
