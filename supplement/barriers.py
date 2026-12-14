"""Force normalized barriers independently of the matching algorithm."""
from collections import Counter
from itertools import chain
from allocate import describe,trade,mask,parity,Barrier
from audit import require,verify,surplus


def run():
    counts=Counter()
    traces=Counter()
    def test(t,j,n,x,h,d,kind):
        mark=0 if j==t else None
        require(len(x)==n+t+1+j and t+1<=n and j<=n,(n,t,j,len(x)))
        x=x+[0]*(n-j)
        f=surplus(n,x)
        require(min(f[1:])>=t,('surplus',kind,x))
        for A in range(1<<n):
            m=t+1+j+A.bit_count()-f[-1-A]
            require(m<=min(3*A.bit_count(),2*A.bit_count()+t+1)
                    and (A.bit_count()!=1 or m<=2),('cap',kind,A,m))
        cert=describe(n,x,[n-1] if h else [],range(d),mark)
        require(cert.deficiency>=2,(kind,cert))
        ev=[]
        B=trade(n,x,t+1,j,cert,ev)
        for r,u in [(2,1),(17,1),(1,0)]:
            counts['checks']+=verify(n,x,B,r,u)
        counts['forced']+=1
        counts[kind]+=1
        traces.update(ev)
        if t==4:
            found=parity(n,tuple(x),mark)
            require(isinstance(found,Barrier) and found.deficiency>=cert.deficiency,'matching')
            B=trade(n,x,t+1,j,found,[])
            counts['rediscovered']+=1
            counts['checks']+=verify(n,x,B,5,2)

    for t in range(4,9):
        for mode in ['units','extra2','extra3','slack','deficit','zero','paired']:
            # Marked owner 0 sees only the deleted stock.
            d=t+1+int(mode in ('slack','deficit'))
            a=1
            x=[]
            if mode in ('extra2','extra3'):
                q=2 if mode=='extra2' else 3
                x=[6]*(2+q)
                a+=2
            elif mode=='deficit':
                x=[30]+[24]*4
                a+=4
                q=1
            elif mode=='zero':
                x=[6,4,4]
                a+=2
                q=1
            elif mode=='paired':
                x=[6]*3
                a+=2
                q=1
            else:q=0
            n=a+t+1-q-int(d>t+1)
            x=[(1<<n)-1]*d+x+[1<<i for i in range(a,n) for _ in range(2)]
            test(t,t,n,x,0,d,mode)
        for j in (t,t+1,t+2):
            for I in range(3):
                for mode in ('few','enough'):
                    d=t+1 if j==t else t-1
                    groups=(t+2 if j==t else j+3)-I
                    start=int(j==t)
                    n=groups+start+1
                    z=1<<(n-1)
                    hit=2-I+int(mode=='enough')
                    x=[(1<<n)-1]*d+[z]*I
                    for a in range(groups):
                        x+=[(1<<(start+a))+(z if a<hit else 0),1<<(start+a)]
                    test(t,j,n,x,1,d,'special '+mode)
            if j>t:
                n=j+2
                test(t,j,n,[(1<<n)-1]*(t+1)+[1<<i for i in range(1,n) for _ in range(2)],0,t+1,'unmarked large')
                n=j+1
                test(t,j,n,[(1<<n)-1]*(t-1)+[3]*5+[1<<i for i in range(2,n) for _ in range(2)],0,t-1,'unmarked low')
        # The marked small-deletion case with t+1 components.
        n=t+2
        test(t,t,n,[(1<<n)-1]*(t-1)+[3]*4+[1<<i for i in range(2,n) for _ in range(2)],0,t-1,'marked low')
    test(4,5,6,[63]+[3]*5+[12]*5+[48]*5,0,1,'three sides')
    require(all(traces[k]>0 for k in ('special triple','avoid special','double 1','double 2',
            'trim deficit','trim zero','marked large 1','plain small 1','plain large 0')),traces)
    print(dict(sorted(counts.items())))
    print(dict(sorted(traces.items())))
    print('PASS')

if __name__=='__main__':run()
