"""Surplus s-1. Matching, flow and guarded slots adapted from lines and pencil."""
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
import networkx as nx


class OutsideDomain(ValueError):
    """A sufficient condition was not met."""


def check(ok,info):
    if not ok:raise ValueError(info)


def inputs(n,masks,ratio):
    x=list(masks)
    check(type(n) is int and n>0 and all(type(z) is int and 0<=z<1<<n for z in x),'masks')
    check(type(ratio) in (int,str,Fraction),'exact ratio')
    r=Fraction(ratio)
    check(r>=1,'range')
    return x,r


def visible(x,i,j):
    return (x[j]>>i)&1


def verify(n,x,board,r):
    check(len(board)==n and all(board),'piles')
    check(sorted(z for row in board for z in row)==list(range(len(x))),'partition')
    for i,row in enumerate(board):
        prices=[1 if v>>i&1 else r for v in x]
        bills=[sum(prices[z] for z in p) for p in board]
        check(all(bills[i]-prices[z]<=min(bills) for z in row),('EFX',i,row,bills))


def matching(x,slots,items,limited=None):
    """Alternating paths from distinct (agent,slot) vertices."""
    result={}
    owner={}
    for v in slots:
        queue=[v]
        visited={v}
        pred={}
        done=False
        for a in queue:
            for j in items:
                if limited and a in limited and j not in limited[a]:continue
                if j in pred or not visible(x,a[0],j):continue
                pred[j]=a
                if j not in owner:
                    while True:
                        slot=pred[j]
                        prev=result.get(slot)
                        result[slot]=j
                        owner[j]=slot
                        if slot==v:break
                        j=prev
                    done=True
                    break
                if owner[j] not in visited:
                    queue.append(owner[j])
                    visited.add(owner[j])
            if done:break
    return result


def balance(x,owners,items,demand,limited=None):
    slots=[(i,a) for i in owners for a in range(demand[i])]
    M=matching(x,slots,items,limited)
    if len(M)<len(slots):raise OutsideDomain('cheap slots')
    return {i:[M[i,a] for a in range(demand[i])] for i in owners}


def restore(x,r,board,held,trace,core):
    for i,z in held.items():
        check(len(board[i])==1 and visible(x,i,z),'waiting invariant')
        j=min(range(len(board)),key=lambda h:sum(1 if visible(x,i,t) else r for t in board[h]))
        if j!=i:trace.append('displaced core' if j in core else 'displaced other')
        board[i],board[j]=board[j],board[i]
        board[i].append(z)



def cut(n,x,c=1,force=None,root=None,edges=(),largest=True):
    """Minimize |N(A)| - c|A| - root(A) - internal_edges(A)."""
    if isinstance(force,int):force=(force,)
    return _cut(n,tuple(x),c,tuple(force or ()),root,tuple(edges),largest)


@lru_cache(maxsize=4096)
def _cut(n,x,c,force,root,edges,largest):
    scale=n+1
    inf=(5*n+len(x)+len(edges)+4)*scale
    G=nx.DiGraph()
    for i in range(n):
        G.add_edge('src',i,capacity=inf if i in force else
                   scale*(c+int(i==root))+(1 if largest else -1))
    for a,(u,v) in enumerate(edges):
        e=('edge',a)
        G.add_edge('src',e,capacity=scale)
        for i in (u,v):G.add_edge(e,i,capacity=inf)
    for j,z in enumerate(x):
        G.add_edge(n+j,'sink',capacity=scale)
        while z:
            bit=z&-z
            G.add_edge(bit.bit_length()-1,n+j,capacity=inf)
            z-=bit
    _,(left,_)=nx.minimum_cut(G,'src','sink')
    A=frozenset(i for i in range(n) if i in left)
    mask=sum(1<<i for i in A)
    val=sum(bool(mask&z) for z in x)-c*len(A)-int(root in A)-sum(u in A and v in A for u,v in edges)
    return val,A


def cheap_piles(n,x,t,r,j,active,trace,*,order=None,skip=None,guard=None):
    """Allocate wholly cheap piles before adding empty chores or exchanging singletons."""
    h=int(r)
    owners=[i for i in range(n) if i!=skip]
    if order is None:order=sorted(active)
    check(1<=j<=t,"pile count")
    exchange=(h-1)*j>=t
    extra=max(0,t-j*h)
    base,rem=divmod(t-extra,j)
    demand={i:2+base+int(a<rem) for a,i in enumerate(order)}
    rest=[i for i in owners if i not in active]
    check(extra<=len(rest),'ordinary room')
    demand.update({i:1+int(a<extra) for a,i in enumerate(rest)})
    trace.append('exchange' if exchange else 'lower' if extra else 'middle')
    pool=[z for z,v in enumerate(x) if v]
    limited=None
    if guard is not None and exchange:
        permitted={z for z in pool if not (x[z]&mask(guard))}
        limited={(i,0):permitted for i in active}
        trace.append('guarded')
    B=balance(x,owners,pool,demand,limited)
    board=[B.get(i,[]) for i in range(n)]
    check(sorted(z for row in board for z in row)==pool,'cover')
    empty=[z for z,v in enumerate(x) if not v]
    if skip is not None:board[skip]=[empty.pop(),empty.pop()]
    held={}
    for i,row in enumerate(board):
        if i==skip:continue
        if exchange and len(row)==1:
            held[i]=row.pop()
            row.append(empty.pop())
        elif not exchange and i not in active:
            row.append(empty.pop())
    check(not empty,'empty stock')
    restore(x,r,board,held,trace,set(range(n))-set(held))
    return board



def base(n,x,owners,pool,num,extras=(),width=1):
    """Fill mandatory layers, then num distinct slots of the next layer."""
    slots=[(i,a) for a in range(width+1) for i in owners]
    regular=set(pool)-set(extras)
    M=matching(x,slots,pool,{(i,a):regular for i in owners for a in range(1,width+1)} if extras else None)
    if any((i,a) not in M for i in owners for a in range(width)) or len(M)<width*len(owners)+num:return None
    B=[[] for _ in range(n)]
    for i in owners:
        B[i].extend(M[i,a] for a in range(width))
        if num and (i,width) in M:
            B[i].append(M[i,width])
            num-=1
    return B


def fill(x,B,marked):
    empty=[z for z,v in enumerate(x) if not v]
    for i in range(len(B)):
        if i not in marked:B[i].append(empty.pop())
    check(not empty,'empty stock')
    return B


def compress(n,x,s,pairs,items):
    y=x+[x[a]|x[b] for a,b in pairs]
    removed={z for pair in pairs for z in pair}
    ids=list(range(len(x),len(y)))
    pool=[z for z in items if z not in removed]+ids
    wide=int(s>n)
    B=base(n,y,range(n),pool,s-wide*n,ids,1+wide)
    if B is None:return None
    marked=[]
    for m,pair in zip(ids,pairs):
        i=next(i for i,P in enumerate(B) if m in P)
        check(i not in marked,'double expansion')
        marked.append(i)
        B[i].remove(m)
        B[i].extend(pair)
    return fill(x,B,marked)



def single_mark(n,x,s,items,trace):
    for size in [2,3]:
        for mark in combinations(items,size):
            a,b=mark[:2]
            common=x[a]&x[b]
            if size==3:common&=x[mark[2]]
            if common.bit_count()>1:continue
            if not common and size==2:
                B=compress(n,x,s,[mark],items)
                if B is not None:
                    trace.append('single compression')
                    return B
                continue
            owners=common or (x[a]&x[b])
            if not owners:continue
            p=owners.bit_length()-1
            pool=[z for z in items if z not in mark]
            wide=int(s>n)
            B=base(n,x,[i for i in range(n) if i!=p],pool,s-1-wide*(n-1),width=1+wide)
            if B is not None:
                left=set(pool)-{z for row in B for z in row}
                check(len(left)==3-size,'single spare')
                B[p]=list(mark)+sorted(left)
                trace.append('unique pair' if size==2 else 'triple')
                return fill(x,B,[p])
    return None


def one(n,x,s,r,items,rows,parts,trace):
    B=single_mark(n,x,s,items,trace)
    if B is not None:return B
    check(parts,'a tight block is required')
    # Test all outside representatives, checking every member of each candidate tight block.
    for H in parts:
        out=[i for i in range(n) if i not in H]
        out.sort(key=lambda i:-rows[i][0])
        for skip in sorted(H):
            for u,v in combinations(out,2):
                if avoiding(n,x,(u,v),skip)[0]>=s+2:
                    trace.append('exterior pair')
                    return cheap_piles(n,x,s,r,2,{u,v},trace,order=[u,v],skip=skip,guard=H)
    raise ValueError(('exterior pair missing',x))


def exterior(n,x,s,r,parts,trace):
    for C,D in combinations(parts,2):
        A=C|D
        value,plane=cut(n,x,force=A)
        if value!=s+1 or sum(bool(z&mask(A)) for z in x)-len(A)<=s+1:continue
        _,K=cut(n,x,force=A,largest=False)
        H=next(H for H in parts if H&K and not H&A)
        for E in parts:
            if E&plane:continue
            if min(cut(n,x,force=E|S)[0] for S in (C,D))<=s:continue
            order=[min(C),min(D),min(E)]
            skip=min(H&K)
            check(avoiding(n,x,order,skip)[0]>=s+3,'triple bound')
            trace.append('exterior triple')
            return cheap_piles(n,x,s,r,3,set(order),trace,order=order,skip=skip,guard=H)
    raise ValueError(('exterior triple missing',x))



def mask(S):
    return sum(1<<i for i in S)


def restrict(x,R,items):
    return [sum(((x[z]>>i)&1)<<a for a,i in enumerate(R)) for z in items]


def avoiding(n,x,P,skip):
    R=[i for i in range(n) if i!=skip]
    return cut(n-1,restrict(x,R,range(len(x))),force=[R.index(i) for i in P])



def partition(n,x,P,V):
    """Groups outside a fixed maximum minimizer in universe V."""
    R=sorted(V)
    y=restrict(x,R,range(len(x)))
    Q=[R.index(i) for i in P]
    d,F=cut(len(R),y,force=Q)
    groups=[]
    for i in range(len(R)):
        if i in F:continue
        val,H=cut(len(R),y,force=Q+[i])
        check(val==d+1 and F<H,'unit increase')
        C=frozenset(R[v] for v in H-F)
        if C not in groups:groups.append(C)
    priv=[[z for z,v in enumerate(x) if v and not v&~mask(C)] for C in groups]
    check(sum(map(len,groups))==len(R)-len(F) and
          all(len(p)==len(C)+1 for p,C in zip(priv,groups)),'group stock')
    return frozenset(R[i] for i in F),groups,priv


def overloaded(n,x):
    """Minimize a proper set with M(T)>2|T| by repeated restricted tests."""
    def find(S):
        L=sum(bool(v) for v in x)
        for i in sorted(S):
            v,A=cut(n,x,c=2,force=sorted((set(range(n))-S)|{i}))
            if L-2*n-v>0:return set(range(n))-A
        return None
    T=find(set(range(n)))
    while T:
        U=find(T)
        if not U:return sorted(T)
        T=U
    return []


def rotate(n,x,t,j,T,trace):
    V=set(range(n))-set(T)
    B,groups,priv=partition(n,x,[min(V)],V)
    a=len(T)
    check(len(groups)+a==j,'outside classes')
    inside=[[z for z,v in enumerate(x) if v==1<<i] for i in T]
    check(all(len(p)>=2 for p in inside),'few private items')
    classes=[{i} for i in T]+groups
    stocks=inside+priv
    spare=[row.pop() for row in stocks]
    first=[min(B),min(V-B) if V-B else max(B),T[0]]
    order=list(dict.fromkeys(first+list(range(n))))
    q,d=divmod(t,n)
    demand={i:1+q+int(h<d) for h,i in enumerate(order)}
    pool=[z for z,v in enumerate(x) if v and z not in spare]
    P=balance(x,range(n),pool,demand)
    marked=[next(i for i in sorted(C) if any(z in stocks[h] for z in P[i])) for h,C in enumerate(classes)]
    for h,i in enumerate(marked):P[i].append(spare[h-1])
    trace.append('rotate '+str(a)+' '+str(j-a))
    return fill(x,[P[i] for i in range(n)],marked)


def sparse(n,x,t,j,items,trace):
    T=overloaded(n,x)
    if T:return rotate(n,x,t,j,T,trace)
    V=set(range(n))
    pair=next((P for P in combinations(range(n),2) if cut(n,x,force=P)[0]==t+1),None)
    F,groups,priv=partition(n,x,pair or [0],V)
    if len(groups)==j-1:
        for C in groups:
            if len(C)==1 and cut(n,x,force=C)[0]==t:
                F,groups,priv=partition(n,x,C,V)
                break
    if len(groups)>=j:
        trace.append('many groups')
        pairs=[(priv[i][0],priv[(i+1)%j][1]) for i in range(j)]
    else:
        check(len(groups)==j-1,'shortage')
        large=[i for i,C in enumerate(groups) if len(C)>1]
        if len(large)>=2 or (large and len(groups[large[0]])>=3):
            selected=[p[:2] for p in priv]
            for i in range(2):
                a=large[i%len(large)]
                selected[a].append(priv[a][len(selected[a])])
            L=sum(selected,[])
            pairs=list(zip(L[:j],L[j:]))
            trace.append('spare stock')
        else:
            labels=[a for a,C in enumerate(groups) if len(C)==1]
            chosen=[p[:2] for p in priv]
            if large:chosen[large[0]].append(priv[large[0]][2])
            pairs=[]
            for a in labels[:2-len(large)]:
                z=next(z for z in items if x[z]&mask(F) and not x[z]&mask(groups[a])
                       and all(z!=v for v,w in pairs))
                pairs.append((z,chosen[a].pop()))
            L=sum(chosen,[])
            h=len(L)//2
            pairs+=list(zip(L[:h],L[h:]))
            trace.append('supplement '+str(2-len(large)))
    check(len(pairs)==j and len({z for e in pairs for z in e})==2*j and
          all(not x[u]&x[v] for u,v in pairs),'chosen pairs')
    B=compress(n,x,t,pairs,items)
    check(B is not None,('group matching',x,pairs))
    return B



def initial(n,x,t,j,order=None):
    """Find a degree pattern with two marked vertices, or certify a fallback."""
    if order is None:order=list(range(n))
    best=[]
    for a,b in combinations(order,2):
        d,F=cut(n,x,force=(a,b))
        if d>=t+2:return [(a,b)]*3
        if d==t+1:best.append((a,b,F))
    if not best:return []
    for a,b,F in best:
        for c in order:
            if c in F:continue
            d,H=cut(n,x,force=(a,b,c))
            if d>=t+3:return [(a,b)]*2+[(a,c),(b,c)]
    return None


def grow(n,x,t,j,edges,trace,*,inspect=None,marks=None):
    """Keep two degree-three vertices and increase the number of degree-two vertices."""
    a,b=marks or edges[0]
    P={v for e in edges for v in e}
    trace.append('seed '+str(len(P)))
    while True:
        check(len(edges)==len(P)+1 and all(sum(i in e for e in edges)==2+int(i in (a,b))
                                             for i in P),'degrees')
        if inspect:inspect(P,edges)
        if len(P)==j:return [a,b]+sorted(P-{a,b})
        groups=[]
        for i in range(n):
            if i in P:continue
            val,B=cut(n,x,force=i,edges=edges)
            check(val>=t-1,'edge slack')
            if val>t-1:B=frozenset()
            pos=next((l for l,(u,v) in enumerate(edges) if u not in B and v not in B),None)
            if pos is not None:
                u,v=edges.pop(pos)
                edges.extend([(u,i),(v,i)])
                P.add(i)
                trace.append('subdivide')
                break
            if B not in [C for C,w in groups]:groups.append((B,i))
        else:
            check(len(groups)==2,'stall')
            (A,u),(C,v)=groups
            check(A.isdisjoint(C) and len(A)+len(C)==n,'sides')
            if len(P)+1<j:
                edges.extend([(u,v)]*2)
                P.update((u,v))
                trace.append('join')
                continue
            if j==3:return None
            q=j//2
            if len(A)>len(C):A,C=C,A
            left,right=sorted(A)[:q],sorted(C)[:j-q]
            check(len(left)+len(right)==j,'side sizes')
            trace.append('two sides '+('odd' if j%2 else 'even'))
            if j%2:return left+right
            return [left[0],right[0]]+left[1:]+right[1:]


def compressed(n,x,t,j,items,trace):
    G=nx.Graph()
    G.add_nodes_from(items)
    G.add_edges_from((a,b) for a,b in combinations(items,2) if not x[a]&x[b])
    pairs=sorted(tuple(sorted(ab)) for ab in nx.max_weight_matching(G,maxcardinality=True))[:j]
    if len(pairs)<j:return None
    B=compress(n,x,t,pairs,items)
    check(B is not None,('compressed slots',n,x,t,pairs))
    trace.append('compression '+str(j))
    return B


def round_base(n,x,t,rows,trace):
    check(1<=t<=2*n,'round length')
    q,d=divmod(t,n)
    order=list(range(n))
    if not q and t>=2:
        v,A=rows[0]
        if v<t:
            i=next(i for i in order if i not in A)
            order.remove(i)
            order.insert(1,i)
    demand={i:1+q+int(a<d) for a,i in enumerate(order)}
    pool=[z for z,m in enumerate(x) if m]
    B=balance(x,range(n),pool,demand)
    trace.append('round')
    return fill(x,[B[i] for i in range(n)],[])


def remove(n,x,t,r,T,d,trace):
    R=[i for i in range(n) if i not in T]
    b=mask(T)
    private=[z for z,v in enumerate(x) if v and not v&~b]
    B=balance(x,T,private,{i:2+int(a<d) for a,i in enumerate(T)})
    used={z for row in B.values() for z in row}
    rem=[z for z in range(len(x)) if z not in used]
    y=restrict(x,R,rem)
    inner=core(len(R),y,t-d,r,trace)
    for a,i in enumerate(R):B[i]=[rem[z] for z in inner[a]]
    check(not d or all(len(B[i])>1 or not x[B[i][0]] for i in R),'triple protection')
    return [B[i] for i in range(n)]


def local(n,x,t,j,r,items,trace):
    if t>n:
        if j!=3:return None
        sizes=(2,)
    else:sizes=range(1,j+1)
    for a in sizes:
        for T in combinations(range(n),a):
            b=mask(T)
            m=sum(not x[z]&~b for z in items)
            if m<=2*a or (t>n and m<6):continue
            d=int(m==a+j+1 or (j==3 and a==1))
            trace.append('peel '+str(j)+' '+str(a)+' '+str(d))
            return remove(n,x,t,r,T,d,trace)
    return None


def core(n,x,t,r,trace,*,inspect=None):
    items=[z for z,v in enumerate(x) if v]
    j=len(items)-n-t
    check(len(x)==2*n+t and 0<=j<=min(t-2,n) and t+j<=2*n,'core range')
    check(not j or t-(int(r)-1)*j<=n,'increment room')
    rows=[cut(n,x,force=i) for i in range(n)]
    lam=min(v for v,A in rows)
    check(lam>=t-1,'core surplus')
    trace.append('wide' if t>n else 'standard')
    if not j:return round_base(n,x,t,rows,trace)
    if j==1 and lam>=t:
        h=int(r)
        if h>=t+1:
            try:
                from . import ac as _ac
            except ImportError:
                import ac as _ac
            trace.append('one owner AC')
            return _ac.inner(n,x,t,r,trace)
        p=next((i for i in range(n) if rows[i][0]>=t+1),None)
        if p is not None:
            trace.append('one owner')
            return cheap_piles(n,x,t,r,1,{p},trace)
        blocks=list(dict.fromkeys(A for v,A in rows if v==t))
        check(len(blocks)>=2,'two surplus-t blocks')
        u,v=min(blocks[0]),min(blocks[1])
        pool=[z for z,val in enumerate(x) if val]
        empty=[z for z,val in enumerate(x) if not val]
        if h<t:
            extra=t-h
            rest=[v]+[i for i in range(n) if i not in (u,v)]
            check(extra<=len(rest),'ordinary room')
            demand={u:h+2}
            demand.update({i:1+int(a<extra) for a,i in enumerate(rest)})
            trace.append('one owner two-block lower')
        else:
            demand={i:t+1 if i==u else 2 if i==v else 1 for i in range(n)}
            trace.append('one owner two-block equal')
        B=balance(x,range(n),pool,demand)
        board=[B[i] for i in range(n)]
        for i in range(n):
            if i!=u:board[i].append(empty.pop())
        check(not empty,'empty stock')
        return board
    if j in (2,3):
        B=local(n,x,t,j,r,items,trace)
        if B is not None:return B
        B=compressed(n,x,t,j,items,trace)
        if B is not None:return B
    parts=list(dict.fromkeys(A for v,A in rows if v==t-1))
    if j==1:return one(n,x,t,r,items,rows,parts,trace)
    if j==2:
        for a,b in combinations(range(n),2):
            if cut(n,x,force=(a,b))[0]>=t+2:
                trace.append('direct pair')
                return cheap_piles(n,x,t,r,2,{a,b},trace)
        check(lam==t-1 and t>=5,'two owner exception')
        return exterior(n,x,t,r,parts,trace)
    E=initial(n,x,t,j)
    if not E:
        check(j>=4,('missing seed',n,x))
        return sparse(n,x,t,j,items,trace)
    order=grow(n,x,t,j,E,trace,inspect=inspect)
    check(order is not None,'three-pair alternative')
    return cheap_piles(n,x,t,r,j,set(order),trace,order=order)


def project(n,x,s,r,trace):
    L=sum(bool(v) for v in x)
    val,R=cut(n,x,c=3,largest=False)
    if L-3*n-val<=0:return core(n,x,s,r,trace)
    T=[i for i in range(n) if i not in R]
    k=len(R)
    j0=sum(bool(v&mask(R)) for v in x)-k-s
    h=int(r)
    d=1 if j0<0 else 0 if not j0 else max(0,(s-k-(h-1)*j0+h-1)//h)
    check(j0>=-1 and d<=len(T),'projection shift')
    trace.append('project '+str(j0)+' '+str(d))
    return remove(n,x,s,r,T,d,trace)


def allocate(n,masks,ratio,*,trace=None):
    """Theorem AG. The returned nonempty piles use original item indices."""
    x,r=inputs(n,masks,ratio)
    s=len(x)-2*n
    j=sum(bool(v) for v in x)-n-s
    if not 5<=s<=n or not 0<=j<=s-2:raise OutsideDomain('inventory')
    if any(cut(n,x,force=i)[0]<s-1 for i in range(n)):raise OutsideDomain('surplus')
    log=[] if trace is None else trace
    if r<2:
        B=[[] for i in range(n)]
        left=list(range(len(x)))
        for i in list(range(s))+list(range(n))*2:
            z=next((a for a in left if visible(x,i,a)),left[0])
            B[i].append(z)
            left.remove(z)
        log.append('small')
    else:B=project(n,x,s,r,log)
    verify(n,x,B,r)
    for i,row in enumerate(B):
        prices=[1 if visible(x,i,z) else r for z in row]
        check(sum(prices)-min(prices)<=2*r,'deletion bound')
    return B

