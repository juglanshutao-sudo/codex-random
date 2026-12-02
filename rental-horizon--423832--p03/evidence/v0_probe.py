from fractions import Fraction as F
B=4
weights=[B**(t-1)*(B-1)**(B-t) for t in range(1,B+1)]
p=[F(w,sum(weights)) for w in weights]
def cost(t,h): return h if t>h else B+t-1
print("distribution",p)
print("fixed E[cost]/OPT",[sum(prob*cost(t,h) for t,prob in enumerate(p,1))/min(h,B) for h in range(1,2*B+1)])
et=sum(t*prob for t,prob in enumerate(p,1))
print("adaptive E[cost]/E[OPT]",(et+B-1)/et)
