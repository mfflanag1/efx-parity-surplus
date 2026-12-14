"""EFX on the surplus boundary. Base flow and rooted routines adapted from weave. Items and agents are numbered from zero."""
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


def choose(n,x,s,j,root,trace,*,order=None,inspect=None):
    """Construct the list of edges. The unspent vertex is the current tip."""
    order=list(range(n)) if order is None else order
    tip=root
    edges=[]
    picked={root}
    if inspect:inspect(root,tip,edges,picked)
    for _ in range(min(s,j-1)):
        val,B=cut(n,x,force=tip,root=root,edges=edges)
        check(val>=s,'negative slack')
        new=next((i for i in order if i not in picked and (val>s or i not in B)),None)
        if new is not None:
            edges.append((new,tip))
            trace.append('insert')
        else:
            new=next(i for i in order if i not in picked)
            check(new in B,'blocked set')
            pos=next(z for z,(a,b) in enumerate(edges) if a not in B and b not in B)
            u,v=edges.pop(pos)
            edges.extend([(u,tip),(new,v)])
            trace.append('replace')
        tip=new
        picked.add(tip)
        check(set(a for a,b in edges)==picked-{root} and set(b for a,b in edges)==picked-{tip},
              'endpoint accounting')
        if inspect:inspect(root,tip,edges,picked)
    return picked,tip


def extend_triples(n,x,s,board,trace):
    """Augment the cheap matching to cover every nonempty item, then lower excess triples."""
    items=[j for j,z in enumerate(x) if z]
    # Recompute with the original slots first. Later augmentations keep them covered.
    slots=[(i,a) for i in range(n) for a in range(len(board[i]))]
    slots.extend((i,a) for i in range(n) for a in range(len(board[i]),3))
    M=matching(x,slots,items)
    check(len(M)==len(items),'three slots')
    out=[[] for i in range(n)]
    for (i,_),j in M.items():out[i].append(j)
    check(all(len(out[i])>=len(board[i]) for i in range(n)),'lost slot')
    while sum(len(p)==3 for p in out)>s:
        queue=[i for i,row in enumerate(out) if len(row)==3]
        seen=set(queue)
        prev={}
        for i in queue:
            for z in out[i]:
                for v in range(n):
                    if v not in seen and visible(x,v,z):
                        seen.add(v)
                        prev[v]=i,z
                        queue.append(v)
        end=next((i for i in queue if len(out[i])==1),None)
        check(end is not None,'excess triple cut')
        while end in prev:
            i,z=prev[end]
            out[i].remove(z)
            out[end].append(z)
            end=i
        trace.append('reduce triples')
    check(sum(len(p)==3 for p in out)==s,'number of triples')
    return out



def mask(S):
    return sum(1<<i for i in S)


def blocks(n,x,t):
    cuts=[cut(n,x,force=i) for i in range(n)]
    if min(v for v,A in cuts)<t:raise OutsideDomain('low surplus')
    for i,(v,A) in enumerate(cuts):
        if v>t:return i,[]
    return None,list(dict.fromkeys(A for v,A in cuts))


def flat(n,x,t,order):
    """Balanced cheap base sizes with the larger bases first."""
    q,d=divmod(t,n)
    check(0<=q<=2 and q*n+d<=2*n,'flat range')
    return {i:1+q+int(a<d) for a,i in enumerate(order)}


def plain(n,x,t,trace):
    trace.append('round')
    B=balance(x,range(n),[z for z,v in enumerate(x) if v],flat(n,x,t,range(n)))
    empty=[z for z,v in enumerate(x) if not v]
    return [B[i]+[empty[i]] for i in range(n)]


def compress(n,x,t,parts,pair,trace):
    trace.append('compressed')
    a,b=pair
    first=[min(p) for p in parts[:2]]
    order=first+[i for i in range(n) if i not in first]
    pool=[z for z,v in enumerate(x) if v and z not in pair]+[len(x)]
    B=balance(x+[x[a]|x[b]],range(n),pool,flat(n,x,t,order))
    empty=[z for z,v in enumerate(x) if not v]
    for i in range(n):
        if len(x) in B[i]:
            B[i].remove(len(x))
            B[i].extend([a,b])
        else:B[i].append(empty.pop())
    return [B[i] for i in range(n)]


def cross(n,x,t,parts,trace):
    """Each block has one surplus private chore, with t-1 shared chores."""
    j=len(parts)-1
    trace.append('private cycle' if j>1 else 'two private blocks')
    check(j==sum(bool(z) for z in x)-n-t,'block count')
    if j==1:
        # At t=1 compress across the two disjoint blocks, losing no tight set.
        pair=tuple(next(z for z,v in enumerate(x) if v&mask(B)) for B in parts)
        check(not (x[pair[0]]&x[pair[1]]),'distinct blocks')
        return compress(n,x,t,parts,pair,trace)
    priv=[[z for z,v in enumerate(x) if v and not v&~mask(B)] for B in parts]
    check(all(len(S)==len(B)+1 for S,B in zip(priv,parts)),'private count')
    spare=[row.pop() for row in priv[:j]]
    last=min(parts[-1])
    order=[last]+[i for i in range(n) if i!=last]
    pool=[z for z,v in enumerate(x) if v and z not in spare]
    B=balance(x,range(n),pool,flat(n,x,t,order))
    owners=[next(i for i in sorted(parts[a]) if any(z in priv[a] for z in B[i])) for a in range(j)]
    for a,i in enumerate(owners):B[i].append(spare[(a+1)%j])
    empty=[z for z,v in enumerate(x) if not v]
    for i in range(n):
        if i not in owners:B[i].append(empty.pop())
    return [B[i] for i in range(n)]


def two_sides(n,x,t,A,C,trace):
    trace.append('alternating mixed')
    q=(t-1)//2
    U=sorted(A)[:q]
    W=sorted(C)[:q+1]
    spareA=[z for z,v in enumerate(x) if v&mask(A)][:q+1]
    spareC=[z for z,v in enumerate(x) if v&mask(C)][:q]
    pool=[z for z,v in enumerate(x) if v and z not in spareA+spareC]
    demand={i:1+int(i in U+W) for i in range(n)}
    B=balance(x,range(n),pool,demand)
    for i,z in zip(U+W,spareC+spareA):B[i].append(z)
    empty=[z for z,v in enumerate(x) if not v]
    for i in range(n):
        if i not in U+W:B[i].append(empty.pop())
    return [B[i] for i in range(n)]


def cheap_piles(n,x,t,r,j,active,trace,*,order=None,skip=None,guard=None,tip=None):
    """Allocate wholly cheap piles before adding empty chores or exchanging singletons."""
    h=int(r)
    owners=[i for i in range(n) if i!=skip]
    if order is None:order=sorted(active)
    if j<=t:
        exchange=(h-1)*j>=t
        extra=max(0,t-j*h)
        base,rem=divmod(t-extra,j)
        demand={i:2+base+int(a<rem) for a,i in enumerate(order)}
        rest=[i for i in owners if i not in active]
        check(extra<=len(rest),'ordinary room')
        demand.update({i:1+int(a<extra) for a,i in enumerate(rest)})
        trace.append('exchange' if exchange else 'lower' if extra else 'middle')
    else:
        check(skip is None,'skipped owner in abundant case')
        demand={i:1+2*int(i in active)-int(i==tip) for i in owners}
        trace.append('abundant')
        exchange=True
    pool=[z for z,v in enumerate(x) if v]
    limited=None
    if guard is not None and exchange:
        permitted={z for z in pool if not (x[z]&mask(guard))}
        limited={(i,0):permitted for i in active}
        trace.append('guarded')
    B=balance(x,owners,pool,demand,limited)
    board=[B.get(i,[]) for i in range(n)]
    if j>t:board=extend_triples(n,x,t,board,trace)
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


def single(n,x,t,r,parts,trace):
    for a,b in combinations((z for z,v in enumerate(x) if v),2):
        if not (x[a]&x[b]):return compress(n,x,t,parts,(a,b),trace)
    # Avoid one member of a block and test one representative per outside block.
    for A in parts:
        skip=min(A)
        y=[z&~(1<<skip) for z in x]
        for B,C in combinations([p for p in parts if p!=A],2):
            a,b=min(B),min(C)
            # The avoided agent must not enter the objective.
            V=[i for i in range(n) if i!=skip]
            masks=[sum(((z>>i)&1)<<k for k,i in enumerate(V)) for z in y]
            if cut(n-1,masks,force=(V.index(a),V.index(b)))[0]>=t+2:
                trace.append('double empty')
                return cheap_piles(n,x,t,r,2,{a,b},trace,skip=skip,guard=A)
    raise ValueError('all blocks fail the exterior test')


def cycles(n,x,t,j,start,trace,*,order=None,inspect=None):
    """Return a cycle system or a final alternating cut."""
    a,b=start
    edges=[(a,b),(b,a)]
    picked={a,b}
    if order is None:order=list(range(n))
    if inspect:inspect(picked,edges)
    while len(edges)<min(j,t):
        groups=[]
        for i in order:
            if i in picked:continue
            value,B=cut(n,x,force=i,edges=edges)
            check(value>=t,'edge invariant')
            if value>t:B=frozenset()
            pos=next((z for z,(u,w) in enumerate(edges) if u not in B and w not in B),None)
            if pos is not None:
                u,w=edges.pop(pos)
                edges.extend([(u,i),(i,w)])
                picked.add(i)
                trace.append('subdivide')
                break
            if B not in [p for p,v in groups]:groups.append((B,i))
        else:
            check(len(groups)==2,'stall')
            (A,u),(C,w)=groups
            check(A.isdisjoint(C) and len(A)+len(C)==n,'sides')
            if len(edges)+1==j:return None,(A,C)
            edges.extend([(u,w),(w,u)])
            picked.update((u,w))
            trace.append('join pair')
        check(len(edges)==len(picked) and {i for i,h in edges}==picked=={h for i,h in edges},'cycle degrees')
        if inspect:inspect(picked,edges)
    check(len(edges)==min(j,t),'overshot')
    return picked,None


def inner(n,x,t,r,trace):
    j=sum(bool(z) for z in x)-n-t
    check(0<=j<=n and t>0,'inventory')
    if not j:return plain(n,x,t,trace)
    root,parts=blocks(n,x,t)
    if root is not None:
        trace.append('root')
        active,tip=choose(n,x,t,j,root,trace)
        return cheap_piles(n,x,t,r,j,active,trace,tip=tip if j>t else None)
    if t==1:return cross(n,x,t,parts,trace)
    if j==1:return single(n,x,t,r,parts,trace)
    for A,C in combinations(parts,2):
        pair=(min(A),min(C))
        if cut(n,x,force=pair)[0]>=t+2:
            trace.append('cycle')
            active,sides=cycles(n,x,t,j,pair,trace)
            if active is not None:return cheap_piles(n,x,t,r,j,active,trace)
            A,C=sides
            if t==j:return two_sides(n,x,t,A,C,trace)
            trace.append('alternating balanced')
            q=(j-1)//2
            order=sorted(A)[:q]+sorted(C)[:q+1]
            return cheap_piles(n,x,t,r,j,set(order),trace,order=order)
    return cross(n,x,t,parts,trace)



def project(n,x,s,r,trace):
    L=sum(bool(z) for z in x)
    val,A=cut(n,x,c=2,largest=False)
    if L-2*n-val>s:
        c=2
    else:
        val,A=cut(n,x,c=3,largest=False)
        c=3
        if L-3*n-val<=0:A=frozenset(range(n))
    T=[i for i in range(n) if i not in A]
    R=sorted(A)
    p=len(R)
    mask=sum(1<<i for i in R)
    j=sum(bool(z&mask) for z in x)-p-s
    if not p or j<0:raise OutsideDomain('residual surplus')
    trace.append('direct' if not T else 'slope '+str(c))
    k=int(r)
    shift=0 if j==0 else max(0,(s-p-(k-1)*j+k-1)//k)
    check(shift==0 or c==3 and shift<=len(T),'shift')
    if shift:trace.append('shift '+str(shift))
    demand={i:2+int(t<shift) for t,i in enumerate(T)}
    private=[z for z,v in enumerate(x) if v and not (v&mask)]
    outer=balance(x,T,private,demand)
    used={z for row in outer.values() for z in row}
    remaining=[z for z in range(len(x)) if z not in used]
    y=[sum(((x[z]>>i)&1)<<a for a,i in enumerate(R)) for z in remaining]
    t=s-shift
    check(len(y)==2*p+t,'projection count')
    lo,U=cut(p,y,c=3)
    check(sum(bool(m) for m in y)-3*p-lo<=0,'capacity three')
    lo,U=cut(p,y,c=2)
    check(sum(bool(m) for m in y)-2*p-lo<=t,'capacity two')
    trace.append("wide" if t>p else "standard")
    inner_board=inner(p,y,t,r,trace)
    check(not shift or min(map(len,inner_board))>=2,'restoring a triple')
    for a,i in enumerate(R):outer[i]=[remaining[z] for z in inner_board[a]]
    return [outer[i] for i in range(n)]


def allocate(n,masks,ratio,*,trace=None):
    """Return a complete allocation of labelled items, or reject an unsupported input."""
    x,r=inputs(n,masks,ratio)
    s=len(x)-2*n
    check(1<=s<=n,'inventory range')
    log=[] if trace is None else trace
    if r<2:
        board=[[] for i in range(n)]
        left=list(range(len(x)))
        for i in list(range(s))+list(range(n))*2:
            z=next((v for v in left if visible(x,i,v)),left[0])
            board[i].append(z)
            left.remove(z)
        log.append('small')
    else:
        board=project(n,x,s,r,log)
    verify(n,x,board,r)
    for i,row in enumerate(board):
        costs=[1 if visible(x,i,z) else r for z in row]
        check(sum(costs)-min(costs)<=2*r,'deletion bound')
    return board
