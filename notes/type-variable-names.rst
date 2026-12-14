section: type-variable-names
title: In practice
---
Since Python 3.12, you can often skip declaring ``TypeVar`` by hand and write
``def first[T](items: list[T]) -> T`` instead. The naming advice still applies.
Real Python's type checking guide explains `type variables
<https://realpython.com/python-type-checking/#type-variables>`__.
