"""Generate exact labelled witnesses, including induced small-population examples."""
from itertools import combinations
from fractions import Fraction
from random import Random
from allocate import allocate
from audit import surplus
import json

g=Random(126158)
seen=set()


def emit(tag,n,s,j,x):
    x=x+[0]*(n-j)
    g.shuffle(x)
    if (n,tuple(x)) in seen:return False
    if min(surplus(n,x)[1:])<s-1:return False
    if len(x)!=2*n+s:raise ValueError((tag,n,s,j,x))
    seen.add((n,tuple(x)))
    records=[]
    lo=1
    while True:
        log=[]
        B=allocate(n,x,Fraction(2*lo+1,2),trace=log)
        hi=2 if lo==1 else len(x)+1
        if tag!='scattered' or lo==2:hi=lo+1
        for i,P in enumerate(B):
            H=[sum(1-(x[z]>>i&1) for z in Q) for Q in B]
            for z in P:
                w=H[i]-1+(x[z]>>i&1)
                for Q,v in zip(B,H):
                    if v<w:hi=min(hi,1+(len(Q)-len(P)+1)//(w-v))
                if w>2:hi=min(hi,1+(3-len(P))//(w-2))
        if hi<=lo:raise ValueError((x,B,hi,lo,log))
        records.append([lo,hi if hi<=len(x) else 0,B,log])
        if hi>len(x):break
        lo=hi
    print(json.dumps([tag,n,x,records],separators=(',',':')))
    return True



def run():
    for n in range(5,12):
        f=(1<<n)-1
        for s in range(5,n+1):
            t=s-1
            for j in range(-1,n+1):
                emit('row',n,s,j,[f]*s+[f-1]*(n+j))
            for j in range(t,n+1):
                for m in (3,4,5):
                    emit('private',n,s,j,[1]*m+[f]*(s-m)+[f-1]*(n+j))
                if n>=j+2:
                    # A common stock with one excess per class.
                    A=[1<<i for i in range(j+1)]+[f-((1<<(j+1))-1)]
                    emit('classes',n,s,j,[f]*(t-1)+[v for v in A for _ in range(v.bit_count()+1)])
            a=n//2
            b=(1<<a)-1
            emit('two',n,s,t,[b]*(a+t)+[f-b]*(n-a+t+1))
            if s%2:emit('two',n,s,s,[b]*(a+s)+[f-b]*(n-a+s))
            elif 2*(n-a)>=s+1:emit('two',n,s,s,[b]*(a+s-1)+[f-b]*(n-a+s+1))
            if s==5 and n>=6:
                emit('three',n,s,s,[f]+[v for v in (3,12,f-15) for _ in range(v.bit_count()+3)])
        for size in range(2,n-1):
            b=(1<<size)-1
            for m in [2*size+6,3*size+1]:
                if m>n+size+1:continue
                emit('projection',n,5,n,[b]*m+[f-b]*(2*n+5-m))
    for n,s,amount in [(5,5,150),(6,5,350),(6,6,100),(7,5,55),(8,7,45),(10,8,35)]:
        for j in range(s-1,n+1):
            masks=[v for v in range(1,1<<n) if v.bit_count()<=n-2]
            k=0
            for _ in range(5000):
                x=g.choices(masks,k=n+s+j)
                if emit('scattered',n,s,j,x):k+=1
                if k==amount:break
            if k<amount:raise ValueError((n,s,j,k))

if __name__=='__main__':run()
