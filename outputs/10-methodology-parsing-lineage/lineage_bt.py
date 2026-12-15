import sqlite3, collections, json
c=sqlite3.connect('/home/claude/t3/tii_review.db')
q=lambda s,*a:c.execute(s,a).fetchall()
PB=[(r[0],r[1]) for r in q("select first_sale_date,last_sale_date from PRICING_BASIS")]
def pb(d):
    for i,(a,b) in enumerate(PB):
        if (a is None or d>=a) and (b is None or d<=b): return i
R={}
def rates(t):
    if t not in R: R[t]={(s,g,p,a):float(v) for s,g,p,a,v in q("select scenario,gender,pay_term,issue_age,premium from SWL_RATE where tii_code=?",t)}
    return R[t]
ser=collections.defaultdict(list)
for t,pl,vn,sd,nm in q("select tii_code,product_line_id,version_no,sale_date,doc_name from SWL_SOURCE"):
    ser[pl or t].append((sd,vn,t,nm))
out=[]; 
for k,l in ser.items():
    l.sort(key=lambda x:(x[1],x[0]))
    for i in range(1,len(l)-1):
        p,m,n=l[i-1],l[i],l[i+1]
        rp,rm,rn=rates(p[2]),rates(m[2]),rates(n[2])
        same_pn = rp==rn
        cross = len({pb(p[0]),pb(m[0]),pb(n[0])})>1
        out.append(dict(series=k,prev=p[2],mid=m[2],next=n[2],name=m[3],prev_sd=p[0],mid_sd=m[0],next_sd=n[0],
            same_pn=same_pn,mid_eq_prev=(rm==rp),cross=cross,
            same_cells_pn=set(rp)==set(rn)))
n=len(out)
A=[o for o in out if o['same_pn']]
print('triples',n,'series',len(ser))
print('prev==next',len(A),'of which mid==prev',sum(o['mid_eq_prev'] for o in A),'cross',sum(o['cross'] for o in A))
B=[o for o in out if not o['same_pn']]
print('prev!=next',len(B),'mid==prev',sum(o['mid_eq_prev'] for o in B), 'mid==next', sum(rates(o['mid'])==rates(o['next']) for o in B))
# rule: prev==next and not cross
A2=[o for o in A if not o['cross']]
print('prev==next & no cross',len(A2),'correct',sum(o['mid_eq_prev'] for o in A2))
print('bad',[ (o['name'],o['prev_sd'],o['mid_sd'],o['next_sd']) for o in A if not o['mid_eq_prev']])
# first versions count
print('first versions',len(ser), 'single-version series', sum(1 for l in ser.values() if len(l)==1))
json.dump(out,open('bt.json','w'),ensure_ascii=False,default=str)
print('---- candidates when prev!=next')
cnt=collections.Counter()
for o in B:
    a,b2,cn=pb(o['prev_sd']),pb(o['mid_sd']),pb(o['next_sd'])
    eqp=rates(o['mid'])==rates(o['prev']); eqn=rates(o['mid'])==rates(o['next'])
    if b2==a and b2!=cn: cnt[('mid_pb=prev',eqp,eqn)]+=1
    elif b2==cn and b2!=a: cnt[('mid_pb=next',eqp,eqn)]+=1
    elif a==b2==cn: cnt[('all_same_pb',eqp,eqn)]+=1
    else: cnt[('all_diff',eqp,eqn)]+=1
for k,v in sorted(cnt.items()):print(k,v)
# gaps of length 2: prev, m1, m2, next
g2=0;g2ok=0
for k,l in ser.items():
    l.sort(key=lambda x:(x[1],x[0]))
    for i in range(1,len(l)-2):
        rp,rn=rates(l[i-1][2]),rates(l[i+2][2])
        if rp==rn:
            g2+=1; g2ok+= rates(l[i][2])==rp and rates(l[i+1][2])==rp
print('gap2 prev==next',g2,'both mids equal',g2ok)
for k,l in ser.items():
    l.sort(key=lambda x:(x[1],x[0]))
    for i in range(1,len(l)-2):
        rp,rn=rates(l[i-1][2]),rates(l[i+2][2])
        if rp==rn and not (rates(l[i][2])==rp and rates(l[i+1][2])==rp):
            for x in l[i-1:i+3]:
                r=rates(x[2]); print(x, len(r), r==rp, sorted(set((g,p) for s,g,p,a in r))[:8], min(a for *_,a in r), max(a for *_,a in r))
            m1=rates(l[i][2]); diff=[(kk,rp.get(kk),m1.get(kk)) for kk in set(rp)|set(m1) if rp.get(kk)!=m1.get(kk)]
            print(len(diff), diff[:6])
