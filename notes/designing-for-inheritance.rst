section: designing-for-inheritance
title: In practice
---
Start with plain public attributes. If you later need validation, Real
Python's guide to `Python's property() <https://realpython.com/python-property/>`__ shows how to add it
without breaking your API. That's why Python code rarely needs Java-style
`getters and setters <https://realpython.com/python-getter-setter/>`__. When subclassing, `super()
<https://realpython.com/python-super/>`__ keeps the inheritance chain cooperative.
