import sqlite3, statistics, json, collections
c=sqlite3.connect('/home/claude/t3/tii_review.db')
Q={}
def qx(tab,g):
    if (tab,g) not in Q: Q[(tab,g)]={a:q for a,q in c.execute("select age,q from LIFE_TABLE_Q where life_table=? and gender=?",(tab,g))}
    return Q[(tab,g)]
PB=c.execute("select first_sale_date,last_sale_date,interest_rate,loading,early_years,early_multiple,life_table from PRICING_BASIS").fetchall()
def basis(d):
    for a,b,i,l,e,m,t in PB:
        if (a is None or d>=a) and (b is None or d<=b): return i,l,e,m,t
def prem(x,m,g,tab,i,load,early,mult,S=10000):
    q=qx(tab,g); v=1/(1+i); l=1.0; A=0; ann=0; B=0
    for k in range(0,111-x):
        age=x+k
        if k<m: ann+=l*v**k
        d=l*q.get(age,1.0)
        if k<early: B+=d*v**(k+1)*mult*min(k+1,m)
        else: A+=d*v**(k+1)*S
        l-=d
        if l<=1e-12: break
    A+=l*v**(111-x)*S
    return A/((1-load)*ann-B)
res=[]
for t,sd,pu,put,comp in c.execute("select tii_code,sale_date,prem_unit,prem_unit_type,company_code from SWL_SOURCE"):
    if not sd or not pu: continue
    i,l,e,m,tab=basis(sd)
    devs=[]
    for s,g,pt,a,p in c.execute("select scenario,gender,pay_term,issue_age,premium from SWL_RATE where tii_code=? and scenario in ('','自行繳費')",(t,)):
        act=float(p)*10000/pu
        devs.append(act/prem(a,pt,g,tab,i,l,e,m)-1)
    if devs: res.append(dict(t=t,c=comp,sd=sd,n=len(devs),med=statistics.median(devs),mx=max(abs(x) for x in devs)))
print(len(res), sum(r['n'] for r in res))
meds=[r['med'] for r in res]
print('median of version medians',statistics.median(meds), 'min',min(meds),'max',max(meds))
bins=collections.Counter(('≤1%' if abs(m)<=0.01 else '1–3%' if abs(m)<=0.03 else '3–5%' if abs(m)<=0.05 else '>5%') for m in meds); print(bins)
for r in sorted(res,key=lambda r:-abs(r['med']))[:8]: print(r)
json.dump(res,open('recompute.json','w'))
