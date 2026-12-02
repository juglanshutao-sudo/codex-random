"""Bounded, constructive hard-constraint feasibility over the actual eligible graph.

Two fully occupied effective groups use connected-component orientations. The
general solver is an iterative counted finite-domain CSP. Neither enumerates
permutations of interchangeable units. No dependency on the soft cost evaluator.
"""
from collections import Counter, deque
import hashlib
import random


class LimitReached(Exception):
    pass


class Budget:
    def __init__(self,nodes,work):
        self.node_limit,self.work_limit=nodes,work
        self.nodes=self.work=self.backtracks=self.prunes=0

    def tick(self,amount=1):
        if self.work+amount>self.work_limit: raise LimitReached("propagation_work_limit")
        self.work+=amount

    def branch(self):
        if self.nodes>=self.node_limit: raise LimitReached("decision_node_limit")
        self.nodes+=1


def bits(mask):
    while mask:
        low=mask & -mask
        yield low.bit_length()-1
        mask-=low


class Model:
    def __init__(self,p,seed):
        self.p=p; self.cons=p.spec["constraints"]
        self.positions=p.eligible; self.index={v:i for i,v in enumerate(self.positions)}
        self.m=len(self.positions)
        self.neighbors=[[self.index[w] for w in p.neighbors[v]] for v in self.positions]
        self.rows=[[self.index[v] for v in self.positions if v//p.cols==r] for r in range(p.rows)]
        self.cols=[[self.index[v] for v in self.positions if v%p.cols==c] for c in range(p.cols)]
        self.biological=any(self.cons[k] not in (False,None) for k in ("no_adjacent_biological","max_biological_per_row","max_biological_per_column"))
        self.unit_group=p.b if self.biological else p.t
        self.g=len(p.bios) if self.biological else len(p.treatments)
        self.treatment=[p.treatments.index(t) for t,_ in p.bios] if self.biological else list(range(self.g))
        totals=Counter(self.unit_group); self.counts=[totals[g] for g in range(self.g)]
        self.empty=self.g if self.m>p.n else None
        if self.empty is not None: self.counts.append(self.m-p.n); self.treatment.append(-1)
        self.k=len(self.counts)
        self.tmasks=[0]*len(p.treatments)
        for g,t in enumerate(self.treatment):
            if t>=0: self.tmasks[t] |= 1<<g
        self.conflicts=[]
        for g,t in enumerate(self.treatment):
            mask=self.tmasks[t] if t>=0 and self.cons["no_adjacent_treatment"] else 0
            if g!=self.empty and self.cons["no_adjacent_biological"]: mask |= 1<<g
            self.conflicts.append(mask)
        self.fixed={self.index[pos]:self.unit_group[u] for pos,u in p.fixed.items()}
        self.limits={"tr":self.cons["max_treatment_per_row"],"tc":self.cons["max_treatment_per_column"],
                     "br":self.cons["max_biological_per_row"],"bc":self.cons["max_biological_per_column"]}
        self.rng=random.Random(int(hashlib.sha256(f"plate-ledger-initializer-2:{seed}".encode()).hexdigest()[:16],16))
        order=list(range(self.m)); self.rng.shuffle(order); self.position_rank={v:i for i,v in enumerate(order)}
        order=list(range(self.k)); self.rng.shuffle(order); self.group_rank={v:i for i,v in enumerate(order)}

    def entries(self,v,g):
        if g==self.empty: return []
        r,c=divmod(self.positions[v],self.p.cols); t=self.treatment[g]
        entries=[("tr",t,r),("tc",t,c)]
        if self.biological: entries += [("br",g,r),("bc",g,c)]
        return entries

    def scope(self,key):
        kind,g,level=key
        return (self.rows[level] if kind.endswith("r") else self.cols[level],self.tmasks[g] if kind.startswith("t") else 1<<g)

    def expand(self,groups):
        layout=[-1]*self.p.size; buckets=[[] for _ in range(self.g)]
        for u in self.p.free_units: buckets[self.unit_group[u]].append(u)
        for bucket in buckets: self.rng.shuffle(bucket)
        for v,g in enumerate(groups):
            pos=self.positions[v]
            if pos in self.p.fixed:
                u=self.p.fixed[pos]
                if self.unit_group[u]!=g: raise RuntimeError("Initializer moved a fixed group.")
                layout[pos]=u
            elif g!=self.empty:
                if not 0<=g<self.g or not buckets[g]: raise RuntimeError("Initializer group multiplicity failed.")
                layout[pos]=buckets[g].pop()
        if any(buckets): raise RuntimeError("Initializer lost concrete units.")
        return layout


def components(model,budget):
    """All proper two-colorings of a connected bipartite graph are flips."""
    colors={}; parts=[]
    for start in range(model.m):
        budget.tick()
        if start in colors: continue
        colors[start]=0; queue=deque([start]); vertices=[]
        while queue:
            v=queue.popleft(); vertices.append(v); budget.tick()
            for w in model.neighbors[v]:
                budget.tick()
                if w in colors:
                    if colors[w]==colors[v]: return None,colors
                else: colors[w]=1-colors[v]; queue.append(w)
        parts.append(vertices)
    return parts,colors


def component_search(model,budget,info):
    parts,colors=components(model,budget)
    if parts is None: return None,{"kind":"non_bipartite_graph"}
    info["components"]=len(parts); prepared=[]
    for vertices in parts:
        options=[]
        for flip in (0,1):
            usage=Counter(); zero=0; compatible=True
            for v in vertices:
                budget.tick(); g=colors[v]^flip
                if v in model.fixed and model.fixed[v]!=g: compatible=False; break
                zero+=g==0; usage.update(model.entries(v,g))
            if not compatible: continue
            if any(model.limits[key[0]] is not None and n>model.limits[key[0]] for key,n in usage.items()): continue
            options.append({"flip":flip,"zero":zero,"usage":usage})
        if not options:
            return None,{"kind":"component_orientation_conflict","wells":[model.positions[v] for v in vertices],"detail":"Both orientations contradict fixed groups or within-component row/column caps."}
        model.rng.shuffle(options); prepared.append((vertices,options))
    model.rng.shuffle(prepared); prepared.sort(key=lambda pair:(len(pair[1]),-len(pair[0])))
    # Bitset subset-sum proves impossible counts without confusing this with a
    # successful full assignment: row/column coupling is checked by search next.
    suffix=[0]*(len(prepared)+1); suffix[-1]=1
    for i in range(len(prepared)-1,-1,-1):
        reachable=0
        for option in prepared[i][1]:
            budget.tick(max(1,(model.m+63)//64)); reachable |= suffix[i+1]<<option["zero"]
        suffix[i]=reachable
    target=model.counts[0]
    if not (suffix[0]>>target)&1:
        return None,{"kind":"component_cardinality","required_group_0":target,"component_possible_counts":[sorted({o['zero'] for o in opts}) for _,opts in prepared]}
    indices=[0]*len(prepared); chosen=[None]*len(prepared); used=Counter(); zero=0; i=0
    while i>=0:
        if i==len(prepared):
            groups=[-1]*model.m
            for (vertices,_),option in zip(prepared,chosen):
                for v in vertices: groups[v]=colors[v]^option["flip"]
            return groups,None
        options=prepared[i][1]
        if indices[i]>=len(options):
            indices[i]=0; i-=1; budget.backtracks+=1
            if i>=0:
                option=chosen[i]; zero-=option["zero"]; used.subtract(option["usage"]); chosen[i]=None
            continue
        option=options[indices[i]]; indices[i]+=1; budget.branch()
        remaining=target-zero-option["zero"]
        if remaining<0 or not (suffix[i+1]>>remaining)&1:
            budget.prunes+=1; continue
        budget.tick(len(option["usage"])+1)
        if any(model.limits[key[0]] is not None and used[key]+n>model.limits[key[0]] for key,n in option["usage"].items()):
            budget.prunes+=1; continue
        zero+=option["zero"]; used.update(option["usage"]); chosen[i]=option; i+=1
    return None,{"kind":"complete_component_search","detail":"All count-compatible component orientations violate fixed/cap constraints."}


class CountedCSP:
    UNASSIGNED=-2

    def __init__(self,model,budget):
        self.model,self.budget=model,budget
        self.domains=[(1<<model.k)-1]*model.m; self.labels=[self.UNASSIGNED]*model.m
        self.remaining=list(model.counts); self.counts=Counter(); self.trail=[]
        self.queue=deque(range(model.m)); self.queued=set(range(model.m)); self.support=[]

    def change_domain(self,v,mask):
        old=self.domains[v]; mask &= old
        if mask!=old:
            self.trail.append(("d",v,old)); self.domains[v]=mask
            if v not in self.queued: self.queued.add(v); self.queue.append(v)
        return bool(mask)

    def undo(self,mark):
        while len(self.trail)>mark:
            kind,key,old=self.trail.pop()
            if kind=="d": self.domains[key]=old
            elif kind=="l": self.labels[key]=old
            elif kind=="r": self.remaining[key]=old
            else: self.counts[key]=old
        self.queue.clear(); self.queued.clear()

    def assign(self,v,g):
        model=self.model
        if self.labels[v]!=self.UNASSIGNED: return self.labels[v]==g
        if self.remaining[g]<=0: return False
        self.trail.append(("l",v,self.labels[v])); self.labels[v]=g
        self.trail.append(("r",g,self.remaining[g])); self.remaining[g]-=1
        for key in model.entries(v,g):
            old=self.counts[key]; self.trail.append(("c",key,old)); self.counts[key]=old+1
            cap=model.limits[key[0]]
            if cap is None: continue
            if old+1>cap: return False
            if old+1==cap:
                scope,mask=model.scope(key)
                for w in scope:
                    self.budget.tick()
                    if self.labels[w]==self.UNASSIGNED and not self.change_domain(w,self.domains[w]&~mask): return False
        if self.remaining[g]==0:
            for w in range(model.m):
                self.budget.tick()
                if self.labels[w]==self.UNASSIGNED and not self.change_domain(w,self.domains[w]&~(1<<g)): return False
        for w in model.neighbors[v]:
            self.budget.tick()
            if not self.change_domain(w,self.domains[w]&~model.conflicts[g]): return False
        return True

    def propagate(self):
        model=self.model
        while True:
            while self.queue:
                v=self.queue.popleft(); self.queued.remove(v); self.budget.tick()
                mask=self.domains[v]
                if not mask: return False
                if self.labels[v]==self.UNASSIGNED and mask.bit_count()==1:
                    if not self.assign(v,mask.bit_length()-1): return False
                # Several biological groups may all have one forced treatment.
                # Arc pruning propagates that treatment before choosing its bio ID.
                if model.cons["no_adjacent_treatment"]:
                    first=(mask & -mask).bit_length()-1; t=model.treatment[first]
                    if t>=0 and mask & ~model.tmasks[t]==0:
                        for w in model.neighbors[v]:
                            self.budget.tick()
                            if not self.change_domain(w,self.domains[w]&~model.tmasks[t]): return False
            supports=[[] for _ in range(model.k)]
            for v,label in enumerate(self.labels):
                self.budget.tick()
                if label!=self.UNASSIGNED: continue
                for g in bits(self.domains[v]): self.budget.tick(); supports[g].append(v)
            self.support=list(map(len,supports)); changed=False
            for g,remaining in enumerate(self.remaining):
                self.budget.tick()
                if remaining>self.support[g]: return False
                if remaining and remaining==self.support[g]:
                    for v in supports[g]:
                        if self.domains[v]!=(1<<g): changed=True
                        if not self.change_domain(v,1<<g): return False
            if not changed: return True

    def choose(self):
        model=self.model; unassigned=[]
        for v,label in enumerate(self.labels):
            self.budget.tick()
            if label==self.UNASSIGNED:
                unassigned.append((self.domains[v].bit_count(),-sum(self.labels[w]==self.UNASSIGNED for w in model.neighbors[v]),model.position_rank[v],v))
        if not unassigned: return None,[]
        v=min(unassigned)[-1]; choices=list(bits(self.domains[v]))
        def order(g):
            self.budget.tick(len(model.neighbors[v])+1)
            impact=sum((self.domains[w]&model.conflicts[g]).bit_count() for w in model.neighbors[v] if self.labels[w]==self.UNASSIGNED)
            balance=0.0
            if g!=model.empty:
                r,c=divmod(model.positions[v],model.p.cols); t=model.treatment[g]
                balance=(self.counts[("tr",t,r)]-model.p.row_targets[t][r])+(self.counts[("tc",t,c)]-model.p.col_targets[t][c])
            return (-self.remaining[g]/max(1,self.support[g]),impact,balance,model.group_rank[g])
        choices.sort(key=order)
        return v,choices

    def search(self):
        for v,g in self.model.fixed.items():
            if not self.change_domain(v,1<<g): return None,{"kind":"fixed_domain_conflict"}
        if not self.propagate(): return None,{"kind":"root_constraint_propagation","detail":"Fixed/adjacent/cap/cardinality domain propagation found a contradiction."}
        stack=[]
        while True:
            v,choices=self.choose()
            if v is None: return list(self.labels),None
            stack.append([v,choices,0,len(self.trail)])
            while stack:
                v,choices,index,mark=stack[-1]; self.undo(mark)
                if index>=len(choices): stack.pop(); self.budget.backtracks+=1; continue
                self.budget.branch(); g=choices[index]; stack[-1][2]+=1
                if self.change_domain(v,1<<g) and self.propagate(): break
                self.budget.prunes+=1
            if not stack: return None,{"kind":"complete_counted_csp","detail":"All finite group assignments eliminated by exact counts and hard constraints."}


def initialize(p,seed,node_limit=20000,work_limit=5000000,strategy="auto"):
    """Return a feasible concrete witness, a complete proof, or a bounded unknown.

    Nodes count attempted decision alternatives; work counts graph steps, domain
    inspections, cap inspections and approximate 64-bit DP words. Limits are
    reproducible operation budgets, not a promise about wall-clock duration.
    """
    if type(node_limit) is not int or type(work_limit) is not int or node_limit<0 or work_limit<0: raise ValueError("Initializer budgets must be nonnegative integers.")
    if strategy not in {"auto","csp"}: raise ValueError("Initializer strategy must be auto or csp.")
    budget=Budget(node_limit,work_limit); model=Model(p,seed)
    info={"schema_version":1,"method":"counted_csp","status":"unknown","reason":"","node_limit":node_limit,"work_limit":work_limit,
          "grouping":"biological" if model.biological else "treatment","effective_groups":model.g,"layout":None}
    try:
        if p.n>model.m:
            groups=None; proof={"kind":"eligible_capacity","required":p.n,"available":model.m}
        elif not any(value not in (None,False) for value in p.spec["constraints"].values()):
            info["method"]="unconstrained_shuffle"
            free=[model.unit_group[u] for u in p.free_units]+([model.empty]*(model.m-p.n))
            model.rng.shuffle(free); groups=[model.fixed[v] if v in model.fixed else free.pop() for v in range(model.m)]; proof=None
        else:
            if node_limit==0: raise LimitReached("decision_node_limit")
            if work_limit==0: raise LimitReached("propagation_work_limit")
            if strategy=="auto" and model.empty is None and model.g==2 and model.conflicts==[1,2]:
                info["method"]="bipartite_components"; groups,proof=component_search(model,budget,info)
            else: groups,proof=CountedCSP(model,budget).search()
        if groups is None: info.update(status="infeasible",reason="complete_proof",proof=proof)
        else: info.update(status="feasible",reason="concrete_witness",layout=model.expand(groups))
    except LimitReached as exc:
        info.update(status="unknown",reason=str(exc))
    info.update(nodes=budget.nodes,work=budget.work,backtracks=budget.backtracks,prunes=budget.prunes)
    return info
