"""Theorem AH. All items and owners are labelled from zero."""
from dataclasses import dataclass
from functools import lru_cache
import networkx as nx
from prior import ag,ac
from prior.ag import (OutsideDomain, inputs, check, cut, mask, balance, base, restore,
                      fill, matching, visible, restrict, verify)


@dataclass(frozen=True)
class Barrier:
    owners: tuple
    deleted: tuple
    components: tuple
    private: tuple
    deficiency: int


def maximum(G):
    return nx.max_weight_matching(G,maxcardinality=True)


def deficiency(G):
    return len(G)-2*len(maximum(G))


def odd(G):
    return sum(len(C)%2 for C in nx.connected_components(G))


def barrier(G,gap):
    """Delete vertices that increase deficiency until the empty set is optimal."""
    H=G.copy()
    removed=set()
    while odd(H)<gap+len(removed):
        # Every nonempty maximizing Tutte--Berge set has this property at each vertex.
        for a in tuple(H):
            K=H.copy()
            K.remove_node(a)
            if deficiency(K)>gap+len(removed):
                H=K
                removed.add(a)
                break
        else:raise ValueError('no maximizing Tutte set')
    check(odd(H)==gap+len(removed),'deficiency')
    return removed


def describe(n,x,T,D,mark):
    """Connected components in the incidence graph after owner and item deletions."""
    owners=sorted(set(range(n))-set(T))
    L=[z for z,v in enumerate(x) if v and z not in D]
    private=[z for z in L if not x[z]&mask(owners)]
    G=nx.Graph()
    G.add_nodes_from(owners)
    G.add_edges_from((i,n+z) for i in owners for z in L if visible(x,i,z))
    groups=[]
    o=len(private)
    for C in nx.connected_components(G):
        A=tuple(sorted(i for i in C if i<n))
        B=tuple(sorted(z-n for z in C if z>=n))
        groups.append((A,B))
        if mark in A and not B:o+=4
        else:o+=(len(B)-len(A)-int(mark in A))%2
    dummies=max(0,len(L)+len(D)-n-2*(len(x)-2*n))
    gap=o-3*len(T)-int(mark in T)-len(D)-dummies
    return Barrier(tuple(sorted(T)),tuple(sorted(D)),tuple(groups),tuple(private),gap)


@lru_cache(maxsize=2048)
def parity(n,x,mark):
    """Return a cheap matching template, or a maximizing normalized barrier."""
    s=len(x)-2*n
    items=[z for z,v in enumerate(x) if v]
    j=len(items)-n-s
    check(j>=s-1 and (mark is None)==(j>=s),'mode')
    G=nx.Graph()
    G.add_nodes_from(items)
    slots=[]
    for i in range(n):
        copies=[(i,k) for k in range(3+int(i==mark))]
        G.add_nodes_from(copies)
        if i!=mark:G.add_edge(copies[1],copies[2])
        G.add_edges_from((a,z) for a in copies for z in items if visible(x,i,z))
        slots.append(copies)
    for k in range(j-s):
        G.add_edges_from(((n,k),z) for z in items)
    mat=maximum(G)
    gap=len(G)-2*len(mat)
    if not gap:
        mate={v:w for a,b in mat for v,w in ((a,b),(b,a))}
        return tuple(tuple(mate[a] for a in C if isinstance(mate[a],int)) for C in slots)
    D=barrier(G,gap)
    T=[i for i,C in enumerate(slots) if all(a in D for a in C)]
    cert=describe(n,x,T,[z for z in items if z in D],mark)
    check(cert.deficiency==gap and gap>=2,('normalization',cert,gap))
    return cert


def cheapest(n,x,s,r,template,trace):
    B=[list(row) for row in template]
    marked=any(len(row)==4 for row in B)
    if marked:
        check(sum(len(P)==4 for P in B)==1 and sum(len(P)>=3 for P in B)==s-1,'four')
        trace.append('quad')
    else:
        check(sum(len(P)==3 for P in B)==s,'triple count')
        trace.append('odd')
        B=ac.extend_triples(n,x,s,B,trace)
    empty=[z for z,v in enumerate(x) if not v]
    held={}
    for i,P in enumerate(B):
        if len(P)==1:
            if not marked or r>=3:held[i]=P.pop()
            P.append(empty.pop())
    check(not empty,'high singleton count')
    if held:trace.append('restore')
    restore(x,r,B,held,trace,set(range(n))-set(held))
    return B


def small_round(n,x,s,r,trace):
    trace.append('minus one')
    pool=[z for z,v in enumerate(x) if v]
    high=[z for z,v in enumerate(x) if not v]
    P=balance(x,range(n),pool,{i:1+int(i<s-1) for i in range(n)})
    B=[P[i] for i in range(n)]
    held={n-1:B[-1].pop()}
    B[-1].append(high.pop())
    restore(x,r,B,held,trace,set(range(n-1)))
    for i in range(n):B[i].append(high.pop())
    return B



def split(n,x,s,j,parts,trace):
    """Two disjoint sides. Cover as many second slots as the crossing requires."""
    trace.append('separated')
    (A,U),(B,W)=parts
    check(len(A)+len(B)==n and len(U)+len(W)==n+s+j,'sides')
    for a in range(s+1):
        b=s-a
        u=len(U)-len(A)-a
        v=len(W)-len(B)-b
        if not (a<=len(A) and b<=len(B) and 0<=u<=len(B) and 0<=v<=len(A)):continue
        left=base(n,x,A,U,a)
        right=base(n,x,B,W,b)
        check(left is not None and right is not None,'side capacity')
        P=[left[i]+right[i] for i in range(n)]
        used={z for row in P for z in row}
        marks=[]
        for dest,src in [(A,W),(B,U)]:
            for i,z in zip(dest,sorted(set(src)-used)):
                P[i].append(z)
                marks.append(i)
        check(len(marks)==j,'side marks')
        return fill(x,P,marks)
    raise ValueError('side quotas')


def trim(x,parts,trace):
    """Enlarge the omitted group by largest local minimizers of nonpositive surplus."""
    stocks=[]
    for A,B in parts:
        if len(B)<=len(A):continue
        val,U=cut(len(A),restrict(x,A,B))
        check(val in (-1,0),'local minimum')
        if U:trace.append('trim deficit' if val<0 else 'trim zero')
        removed=mask([A[i] for i in U])
        C=[a for i,a in enumerate(A) if i not in U]
        W=[z for z in B if not x[z]&removed]
        check(C and len(W)>len(C),'trimmed class')
        stocks.append((C,W))
    return stocks


def trade(n,x,s,j,cert,trace):
    """Construct a mixed allocation directly from a normalized barrier."""
    T,D,parts,I=cert.owners,cert.deleted,cert.components,cert.private
    t=s-1
    d=len(D)
    h=len(T)
    check(cert.deficiency>=2 and h<=1,'not a barrier')
    trace.append(('marked ' if j==t else 'plain ')+('large' if d>=t else 'small')+' '+str(h))
    if d==0:return split(n,x,s,j,parts,trace)
    stocks=trim(x,parts,trace)
    skip=None
    fixed=[]
    if h:
        z=T[0]
        hits=[(a,next(w for w in W if visible(x,z,w))) for a,(C,W) in enumerate(stocks)
              if any(visible(x,z,w) for w in W)]
        need=3-len(I)
        if len(hits)>=need:
            trace.append('special triple')
            skip=z
            fixed=list(I)+[w for a,w in hits[:need]]
            stocks=[p for a,p in enumerate(stocks) if a not in {k for k,w in hits[:need]}]
        else:
            trace.append('avoid special')
            stocks=[p for a,p in enumerate(stocks) if a not in {k for k,w in hits}]
    quota=j-int(skip is not None)
    stocks.sort(key=lambda p:len(p[0])-len(p[1]))
    sizes=[1]*min(quota,len(stocks))
    more=quota-len(sizes)
    check(0<=more<=len(sizes),'private stock count')
    if more:trace.append('double '+str(more))
    for a in range(more):sizes[a]+=1
    out=[]
    for (C,W),k in zip(stocks,sizes):
        M=matching(x,[(i,0) for i in C],W)
        check(len(M)==len(C),'stock matching')
        reserve=sorted(set(W)-set(M.values()))[:k]
        check(len(reserve)==k,'stock surplus')
        out+=reserve
    pool=[z for z,v in enumerate(x) if v and z not in fixed and z not in out]
    owners=[i for i in range(n) if i!=skip]
    B=base(n,x,owners,pool,s-int(skip is not None))
    check(B is not None,('base shortage',cert,x))
    recipients=[]
    for (C,W),k in zip(stocks,sizes):
        candidates=[i for i in C if any(z in W for z in B[i])]
        check(len(candidates)>=k,'recipients')
        recipients+=candidates[:k]
    for a,z in enumerate(out):
        i=recipients[(a+max(sizes))%quota]
        B[i].append(z)
    if skip is not None:
        B[skip]=fixed
        recipients.append(skip)
    fill(x,B,recipients)
    check(all(2<=len(P)<=3 and sum(visible(x,i,z) for z in P)>=len(P)-1
              and not any(all(visible(x,l,z) for z in P) for l in range(n) if i!=l and l!=skip)
              for i,P in enumerate(B)),'mixed invariants')
    return B



def main_core(n,x,s,j,r,trace):
    """Three-slot cap and transfer cap assumed. Only the upper inventories are new."""
    if j<s-1:
        trace.append('AG')
        return ag.core(n,x,s,r,trace)
    check(n>=s,'core population')
    for i in range(n):
        if x.count(1<<i)==3:
            trace.append('private triple')
            rest=[z for z,v in enumerate(x) if v!=1<<i]
            R=[a for a in range(n) if a!=i]
            y=restrict(x,R,rest)
            B=ac.inner(n-1,y,s-1,r,trace)
            P=[[z for z,v in enumerate(x) if v==1<<i] if a==i else
               [rest[z] for z in B[R.index(a)]] for a in range(n)]
            check(all(len(row)>1 or x[row[0]]==0 for row in P),'singleton return')
            return P
    result=parity(n,tuple(x),0 if j==s-1 else None)
    if isinstance(result,Barrier):
        return trade(n,x,s,j,result,trace)
    return cheapest(n,x,s,r,result,trace)


def project(n,x,s,j,r,trace):
    L=n+s+j
    v,R=cut(n,x,c=2,largest=True)
    if L-2*n-v>s:
        trace.append('cap 2')
    else:
        v,R=cut(n,x,c=3,largest=True)
        if L-3*n-v<=0:return main_core(n,x,s,j,r,trace)
        trace.append('cap 3')
    T=[i for i in range(n) if i not in R]
    R=sorted(R)
    k=len(R)
    b=mask(R)
    inside=[z for z,v in enumerate(x) if v and not v&b]
    j0=j+len(T)-len(inside)
    h=int(r)
    d=1 if j0<0 else 0 if not j0 else max(0,(s-k-(h-1)*j0+h-1)//h)
    check(j0>=-1 and d<=len(T) and k,'projection')
    trace.append('shift '+str(d))
    outer=balance(x,T,inside,{i:2+int(a<d) for a,i in enumerate(T)})
    used={z for row in outer.values() for z in row}
    rem=[z for z in range(len(x)) if z not in used]
    y=restrict(x,R,rem)
    if d:
        trace.append('AC')
        B=ac.inner(k,y,s-d,r,trace)
        check(min(map(len,B))>=2,'triple return')
    else:B=main_core(k,y,s,j0,r,trace)
    for a,i in enumerate(R):outer[i]=[rem[z] for z in B[a]]
    return [outer[i] for i in range(n)]


def allocate(n,masks,ratio,*,trace=None):
    """Complete EFX on m=2n+s, 5<=s<=n, minimum surplus >=s-1."""
    x,r=inputs(n,masks,ratio)
    s=len(x)-2*n
    if not 5<=s<=n:raise OutsideDomain('inventory')
    j=sum(bool(z) for z in x)-n-s
    if any(cut(n,x,force=i)[0]<s-1 for i in range(n)):raise OutsideDomain('surplus')
    log=[] if trace is None else trace
    if r<2:
        log.append('small')
        B=[[] for _ in range(n)]
        left=list(range(len(x)))
        for i in list(range(s))+list(range(n))*2:
            z=next((a for a in left if visible(x,i,a)),left[0])
            B[i].append(z)
            left.remove(z)
    elif j==-1:B=small_round(n,x,s,r,log)
    else:B=project(n,x,s,j,r,log)
    verify(n,x,B,r)
    for i,row in enumerate(B):
        costs=[1 if visible(x,i,z) else r for z in row]
        check(sum(costs)-min(costs)<=2*r,'deletion bound')
    return B

