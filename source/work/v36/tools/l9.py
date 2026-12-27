import pickle,numpy as np,collections,sys
def cl(o,k): 
    return (o['r'],)
S={}
for n in('BEACH','MAINLA','MALL'):
    R=pickle.load(open('/tmp/w_%s.pkl'%n,'rb')); G={}
    for pl in R:
        g=collections.defaultdict(list)
        for o in R[pl]: g[o['id'],o['s']].append(o)
        G[pl]=g
    P=np.array([k[1] for k in G['psp']]); Q=np.array([k[1] for k in G['ps2']]); kp=list(G['psp']); kq=list(G['ps2'])
    # greedy near match (centre within 3 m and radius within 30%), first exact
    used=set(); pair=[]; rest=[]
    ex=collections.defaultdict(list)
    for i,k in enumerate(kp): ex[k[1]].append(i)
    for j,k in enumerate(kq):
        c=[i for i in ex.get(k[1],[]) if i not in used]
        if c: used.add(c[0]); pair.append((c[0],j))
        else: rest.append(j)
    near=[]; onl=[]
    for j in rest:
        d=np.linalg.norm(P[:,:3]-Q[j,:3],axis=1); o=[i for i in np.argsort(d)[:6] if i not in used and d[i]<max(4,.25*Q[j,3]) and .6<P[i,3]/max(Q[j,3],.1)<1.6]
        if o: used.add(o[0]); near.append((o[0],j,d[o[0]]))
        else: onl.append(j)
    po=[i for i in range(len(kp)) if i not in used]
    print('==',n,'zelfde',len(pair),'bijna',len(near),'alleen PS2',len(onl),'alleen PSP',len(po))
    rc=collections.Counter(tuple(sorted({o['r'] for o in G['psp'][kp[i]]})) for i in po); print('  PSP-only modellen',len(rc),[(r,c,round(float(P[[i for i in po if tuple(sorted({o['r'] for o in G['psp'][kp[i]]}))==r][0],3]),1),[o['nt'] for o in G['psp'][kp[[i for i in po if tuple(sorted({o['r'] for o in G['psp'][kp[i]]}))==r][0]]]]) for r,c in rc.most_common(12)])
    S[n]=(R,G,kp,kq,pair,near,onl,po)
    for j in sorted(onl,key=lambda j:-sum(o['ar'] for o in G['ps2'][kq[j]]))[:4]:
        v=G['ps2'][kq[j]]; print('  PS2-only id %04x pos %s dr %s opp %.0f pas %s sect %d'%(kq[j][0],np.round(kq[j][1],0),[o['nt'] for o in v],sum(o['ar'] for o in v),sorted(set().union(*[o['ps'] for o in v])),len(v[0]['sec'])))
pickle.dump(S,open('/tmp/match.pkl','wb'))
