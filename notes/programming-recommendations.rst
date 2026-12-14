section: programming-recommendations
title: In practice
---
Many of the rules in this section are bugs in disguise, not just style.
Comparing to ``None`` with ``==``, a bare ``except:``, or catching too much
in a ``try`` block can hide real errors. Linters flag all of these, so turn
the ``E7`` rules on even if you ignore cosmetic ones.

*Sample Real Python note. Links to the matching tutorial would go here.*
