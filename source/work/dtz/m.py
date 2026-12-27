import sys,struct; sys.path.insert(0,'/home/claude/dtz')
from cmp import *
n=0x15340//4
wa=[x if 0x1000<x<len(A)-256 else 0 for x in struct.unpack_from('<%dI'%n,A,ha[15])]; wb=[x if 0x1000<x<len(B)-256 else 0 for x in struct.unpack_from('<%dI'%n,B,hb[15])]
H=lambda d,p:struct.unpack_from('<I',d,p+8)[0]
