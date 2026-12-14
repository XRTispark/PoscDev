# -*- coding: utf-8 -*-
import sys,io,importlib.util
spec=importlib.util.spec_from_file_location("q",r"tools\analyze\qjs_atoms_v2.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print([n for n in dir(m) if not n.startswith("_")])
