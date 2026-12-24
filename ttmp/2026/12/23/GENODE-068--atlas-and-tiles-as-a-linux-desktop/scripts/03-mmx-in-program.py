# Find 64-bit values that GCC moved through MMX registers in a finished program, also without symbols.
# usage: 03-mmx-in-program.py PROGRAM...
import re, sys
# movq2dq %mmN,%xmmM and, shortly after, pinsrq $1: a 64-bit value that the compiler had kept in an MMX register
for f in sys.argv[1:]:
    b=open(f,'rb').read()
    a=[m.start() for m in re.finditer(rb'\xf3[\x44]?\x0f\xd6[\xc0-\xff]',b)]
    c=[x for x in a if re.search(rb'\x66[\x48-\x4f]\x0f\x3a\x22.\x01',b[x:x+32],re.S)]
    print(f.split('sculpt-lab/')[-1],'movq2dq',len(a),'followed by pinsrq',len(c))
