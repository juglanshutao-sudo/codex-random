"""Independent matrix-space losses without the project's eigenbasis formulas or CV code."""
import numpy as np

grid = np.linspace(0,1,21)
for p,n,spectrum,count,index in [(2,4,'sphere',1000,0),(16,21,'spike',400,2),(16,21,'sphere',200,0)]:
    pop = np.ones(p)
    if spectrum=='spike':
        pop[0] = 12
    cov = np.diag(pop*p/pop.sum())
    ident = np.eye(p)
    logdet = np.linalg.slogdet(cov)[1]
    dissent = flips = gap = 0
    for rep in range(count):
        rng = np.random.default_rng(np.random.SeedSequence([91723,0,index,p,n,rep,0]))
        x = rng.normal(size=(n,p)) @ np.linalg.cholesky(cov).T
        s = x.T@x/n
        def matrices(s,alpha):
            return (1-alpha[:,None,None])*s+alpha[:,None,None]*(np.trace(s)/p)*ident
        def risks(aa):
            model = matrices(s,aa)
            fro = np.sum((model-cov)**2,axis=(1,2))/np.sum(cov**2)
            pred = (np.linalg.slogdet(model)[1]-logdet+np.trace(np.linalg.solve(model,cov),axis1=1,axis2=2)-p)/(2*p)
            return fro,pred
        fro,pred = risks(grid)
        af,ap = fro.argmin(),pred.argmin()
        if af!=ap:
            dissent += 1
            if dissent==1 and spectrum=='sphere':
                print('first discordant sphere',p,n,rep,grid[af],grid[ap],np.linalg.eigvalsh(s))
        gap += abs(af-ap)>=2
        cv = np.zeros(len(grid))
        for k in range(4):
            test = np.arange(n)%4==k
            train = x[~test]
            sfold = train.T@train/len(train)
            exclude_zero = len(train)<p
            if exclude_zero:
                cv[0] = np.inf
            aa = grid[int(exclude_zero):]
            model = matrices(sfold,aa)
            testcov = x[test].T@x[test]
            cv[int(exclude_zero):] += test.sum()*np.linalg.slogdet(model)[1] + np.trace(np.linalg.solve(model,testcov),axis1=1,axis2=2)
        tr = np.trace(s)
        tr2 = np.trace(s@s)
        oas = np.clip((tr2+tr**2)/((n+1)*(tr2-tr**2/p)),0,1)
        f,pr = risks(np.array([oas,grid[cv.argmin()]]))
        tied = np.isclose(f[0],f[1],rtol=1e-10,atol=1e-12) or np.isclose(pr[0],pr[1],rtol=1e-10,atol=1e-12)
        flips += (not tied and (f[0]-f[1])*(pr[0]-pr[1])<0)
    print('p/n/spectrum/replicates/minima differ/at least .10/OAS-CV flips',
          p,n,spectrum,count,dissent,gap,flips)
