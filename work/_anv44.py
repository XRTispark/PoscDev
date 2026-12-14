# -*- coding: utf-8 -*-
import io
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
atoms=[l.split('|',1)[1] if '|' in l else '' for l in lines]
print("first 40 atoms of official app.js.bin:")
for i in range(0,40): print("%4d|%s"%(i,atoms[i].replace("\n","\\n")))
print()
print("last 12:")
for i in range(len(atoms)-12,len(atoms)): print("%4d|%s"%(i,atoms[i].replace("\n","\\n")))
