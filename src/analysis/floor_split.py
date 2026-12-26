import json,glob,os,collections,numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
acc=collections.defaultdict(lambda:[0,0])
for e in ('E5','E6'):
    for fn in glob.glob(f'results/cluster2/*/raw/{e}/*.json'):
        d=json.load(open(fn)); lab=d['label']
        if lab not in('slo','fixed8','edf_predexp'): continue
        w=d['wl']['process']
        for r in d['client']:
            g=r[7]==200 and r[6]<=r[3]
            for grp in ('floor' if r[3]<=8.0001 else 'above', 'bert' if r[1]=='tiny_bert' else None):
                if grp:
                    a=acc[(e,w,grp,lab,d['rep'])]; a[0]+=g; a[1]+=1
for e in ('E5','E6'):
    for w in ('poisson','mmpp'):
        for grp in ('floor','above','bert'):
            for lab in ('slo','edf_predexp'):
                reps=sorted(k[4] for k in acc if k[:4]==(e,w,grp,lab))
                if not reps: continue
                v=lambda l:np.array([acc[(e,w,grp,l,i)][0]/acc[(e,w,grp,l,i)][1] for i in reps])
                x,y=v(lab),v('fixed8')
                print(e,w,grp,lab,'vs fixed8',round(x.mean(),3),round(y.mean(),3),'diff',round((x-y).mean(),3),'lab-wins',int((x>y).sum()),'/',len(reps),'share',round(sum(acc[(e,w,grp,lab,i)][1] for i in reps)/sum(acc[(e,w,g2,lab,i)][1] for g2 in('floor','above') for i in reps),2))
