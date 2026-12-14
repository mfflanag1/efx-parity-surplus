"""Compare the nonbipartite matching to direct Hall tests using only agent subsets."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import json
from audit import surplus,require,verify
from allocate import parity,Barrier,trade,cheapest


def possible(f,n,s,mark):
    # Either s triples, or one four and s-2 triples. All other agents take one.
    agents=[i for i in range(n) if i!=mark]
    for P in combinations(agents,s if mark is None else s-2):
        S=sum(1<<i for i in P)
        if all(2*(A&S).bit_count()+(3 if mark is not None and A>>mark&1 else 0)<=v
               for A,v in enumerate(f)):return True
    return False


def check_cut(n,x,mark,res):
    # Construct the adjacency matrix as bit sets and count odd connected components.
    s=len(x)-2*n
    labels=[z for z,v in enumerate(x) if v]
    nodes=len(labels)
    edges=[]
    removed={labels.index(z) for z in res.deleted}
    for i in range(n):
        count=3+int(i==mark)
        if i in res.owners:removed.update(range(nodes,nodes+count))
        for a,z in enumerate(labels):
            if x[z]>>i&1:
                edges.extend((a,b) for b in range(nodes,nodes+count))
        if i!=mark:edges.append((nodes+1,nodes+2))
        nodes+=count
    for _ in range(len(labels)-n-2*s):
        removed.add(nodes)
        edges.extend((a,nodes) for a in range(len(labels)))
        nodes+=1
    adj=[0]*nodes
    for u,v in edges:
        adj[u]|=1<<v
        adj[v]|=1<<u
    rest=(1<<nodes)-1-sum(1<<a for a in removed)
    count=0
    while rest:
        frontier=rest&-rest
        size=0
        while frontier:
            a=frontier&-frontier
            rest^=a
            size+=1
            frontier=(frontier|adj[a.bit_length()-1])&rest
        count+=size%2
    require(count-len(removed)==res.deficiency>=2,'bad witness')


def run():
    stats=Counter()
    for line in Path('examples.jsonl').read_text().splitlines():
        tag,n,x,_=json.loads(line)
        s=len(x)-2*n
        j=sum(bool(v) for v in x)-n-s
        if n>8 or j<s-1:continue
        f=surplus(n,x)
        if any(x.count(1<<i)>2 for i in range(n)):continue
        if any(f[-1]-f[-1-A]+A.bit_count()>min(3*A.bit_count(),2*A.bit_count()+s)
               for A in range(1<<n)):continue
        stats['profiles']+=1
        for w in ([None] if j>=s else range(n)):
            feas=possible(f,n,s,w)
            R=parity(n,tuple(x),w)
            require(feas!=isinstance(R,Barrier),('Hall mismatch',x,w))
            key='ordinary' if w is None else 'marked'
            if feas:
                stats[key+' feasible']+=1
                require(all(all(x[z]>>i&1 for z in P) for i,P in enumerate(R)),'slots')
                for r in (2,5):
                    B=cheapest(n,x,s,r,R,[])
                    stats['directed comparisons']+=verify(n,x,B,r,1)
            else:
                stats[key+' obstruction']+=1
                check_cut(n,x,w,R)
                B=trade(n,x,s,j,R,[])
                for r,u in [(2,1),(1,0)]:
                    stats['directed comparisons']+=verify(n,x,B,r,u)
    print(dict(sorted(stats.items())))
    print('PASS')

if __name__=='__main__':run()
