"""Apply independent vertical rotations to the bed and magnetization of prefolding sites."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from fold import simulate, Sites, diagnose, profile
for twist in [0,10,20,30,-10,-20,-30]:
    result=[]
    for seed in range(713003,713103):
        org=simulate('pre',seed)
        # Positive yaw moves north towards east in north-east-down convention.
        yaw=np.where(np.arange(len(org.ids))%2,twist,-twist)
        t=np.deg2rad(yaw)
        north,east,down=org.obs.T
        obs=np.column_stack([np.cos(t)*north-np.sin(t)*east,np.sin(t)*north+np.cos(t)*east,down])
        stations=Sites(org.ids,obs,(org.strike+yaw)%360,org.dip)
        diag=diagnose(profile(stations)[0])
        if diag['status']=='resolved':
            result.append(diag['peak'])
    print(twist,'deg_per_limb','resolved',len(result),'peak_range',(min(result),max(result)) if result else None,
          'median',float(np.median(result)) if result else None)
