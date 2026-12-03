from decimal import Decimal as D, localcontext
from sections import SectionModel
r=[1,1.0000000000001,3]
for c,p in [(.4,[.2,.4,.4]),(.5,[.35,.25,.4])]:
    edges=[0,c,.8,3]
    with localcontext() as ctx:
        ctx.prec=75
        rr=[D(str(v)) for v in r]
        f=lambda v,x:1-(1-(D(str(x))/v)**2).sqrt()
        a,b=[[f(v,x)-f(rr[-1],x) for v in rr[:-1]] for x in [c,.8]]
        print("cut",c,"CDF minor (75 digits)",a[0]*b[1]-a[1]*b[0])
    m=SectionModel(r,edges)
    for ref in [None,p]:
        try:
            row=m.equivalent_populations(m.predict(p),ref)[0]
            print("reference",ref,"bounds",row["min"],row["max"])
        except RuntimeError as ex:
            print("reference",ref, str(ex))
for cut in [None,2.5]:
    edges=[.8,2,3] if cut is None else [.8,2,cut,3]
    m=SectionModel([1,1.4,2,3],edges)
    row=m.equivalent_populations(m.predict([.35,.25,.25,.15]))[0]
    print("control",edges,row["min"],row["max"])
