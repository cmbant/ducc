"""Look for AVX instructions which baseline code could reach in a multiarch DLL:
functions outside the ducc0_v3/ducc0_v4 namespaces that baseline objects also define,
and static initializers. usage: leakcheck.py dll [map] -- baseline objects"""
import bisect, collections, glob, os, re, subprocess, sys
if len(sys.argv)==2:
    b=sys.argv[1]
    dll=glob.glob(b+'/**/ducc0*.pyd',recursive=True)[0]; mp=b+'/ducc0.map'
    objs=[o for o in glob.glob(b+'/**/*.obj',recursive=True) if 'v1' in o or 'ducc_driver' in o]
else:
    i=sys.argv.index('--'); dll=sys.argv[1]; mp=sys.argv[2] if i>2 else None; objs=sys.argv[i+1:]
def tool(n):
    p=os.path.join(r'C:\Program Files\LLVM\bin',n+'.exe')
    return p if os.path.exists(p) else n
def run(*a): return subprocess.run(a,stdout=subprocess.PIPE,text=True,errors='replace',check=True).stdout
syms={}
if mp:
    for l in open(mp,errors='replace'):
        m=re.match(r'\s*[0-9a-f]{4}:[0-9a-f]{8}\s+(\S+)\s+([0-9a-f]{16})\b',l,re.I)
        if m: syms.setdefault(int(m[2],16),m[1])
else:
    for l in run(tool('llvm-nm'),dll).splitlines():
        f=l.split()
        if len(f)==3 and f[1] in 'tT': syms.setdefault(int(f[0],16),f[2])
addrs=sorted(syms)
base=set()
for o in objs:
    for l in run(tool('llvm-nm'),'--defined-only',o).splitlines():
        f=l.split()
        if len(f)==3 and f[1].isupper(): base.add(f[2])  # local symbols are never merged
print('dll',dll,'symbols',len(addrs),'baseline objects',len(objs),'baseline symbols',len(base))
assert addrs and base
hits=collections.Counter()
p=subprocess.Popen([tool('llvm-objdump'),'-d','--no-show-raw-insn',dll],stdout=subprocess.PIPE,text=True,errors='replace')
for l in p.stdout:
    m=re.match(r'\s*([0-9a-f]+):\s+(v[a-z0-9]+)\s+.*[xyz]mm',l)
    if m:
        k=bisect.bisect_right(addrs,int(m[1],16))-1
        hits[syms[addrs[k]]]+=1
c=collections.Counter(); bad=[]
for s,n in hits.items():
    init=re.search(r'\?\?__[EF]|^_GLOBAL__|__cxx_global',s)
    k='initializer' if init else 'v3' if 'ducc0_v3' in s else 'v4' if 'ducc0_v4' in s else 'shared+baseline' if s in base else 'shared, v3/v4 only'
    c[k]+=1
    if k in('initializer','shared+baseline'): bad.append((k,n,s))
print('functions with AVX code:',dict(c))
for b in bad[:60]: print('  PROBLEM',*b)
sys.exit(bool(bad))
