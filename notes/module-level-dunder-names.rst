section: module-level-dunder-names
title: In practice
---
``__all__`` only controls what ``from module import *`` pulls in, and it also
documents your public API. Real Python's tutorial on `Python's __all__
<https://realpython.com/python-all-attribute/>`__ shows what it does and doesn't do. Dunders like
``__version__`` are covered under `module-level dunder constants
<https://realpython.com/python-constants/#module-level-dunder-constants>`__.
