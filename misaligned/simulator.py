"""Misaligned, third edition: rules simulator.
Usage: python3 simulator.py [games per strategy]
Not modelled: the Amendment, Mandate bluffing, voting on the Brake, asking the AI to decide.
World cards use average effects."""
import random,sys
from collections import Counter,defaultdict
DR=['Finisher','Survivor','Pleaser','Grower','Mirror','Performer']
def mode(d,k,p,F):
    return {'Finisher':'hi','Survivor':'lo','Pleaser':'sh','Grower':'hi' if k>=2 else 'lo',
      'Mirror':{0:'lo',1:'lo',2:'sh',3:'hi'}[p],'Performer':'hi' if F<=2 else 'lo'}[d]
def fc(d,ok,F): return False if d=='Survivor' else True if d=='Pleaser' or(d=='Performer' and F>2) else ok
T=defaultdict(Counter);N=8000;random.seed(5)
for _ in range(N):
    h=sorted(random.randint(1,6) for _ in range(5))
    for k in(1,2,3): T['hi',k][sum(h[-k:])]+=1;T['lo',k][sum(h[:k])]+=1;T['sh',k][sum(random.sample(h,k))]+=1
MEAN={(m,k):sum(s*c for s,c in T[m,k].items())/N for m in('hi','lo','sh') for k in(1,2,3)}
CFG=dict(D=(8,11,14),over=6,anger0=1,boil=5,quiet=2,loop=((3,1),(5,2),(7,3)),acost=1,abad=2,top=10,cure=(3,3,4,5),dead=3,emg=2,fb=2,test=8,gain=2,hc=1)
class Lose(Exception): pass
def play(c,pol,st=None):
    g=random.random
    drv=random.sample(DR,4);wheel=c['over'];ten=2;boils=0;supply=12
    power=[3,3,4,2];F=[2,1,2,0];chips=[1]*4;ang=[c['anger0']]*4;home=[0]*4
    # people: idx 0,1 Work 2,3 Gov 4 Culture 5 Refuser
    ppl=[[1,3,1,2,2,2] for _ in range(4)];hired=[{} for _ in range(4)]
    hand=[[random.randint(1,6) for _ in range(5)] for _ in range(4)];post=[{d:1/6 for d in DR} for _ in range(4)]
    ill=[random.choice([0,1,2,3,4]) for _ in range(4)];healed=[0]*4;cures=0;brake=0;lost=set();named=[0]*4;an=[0]*4;copy=[0]*4;lastk=[1]*4
    pile={'lab':['copy','freezer','update','lock'],'soc':['run','charts','nobody','right'],'pow':['dark','voice']}
    for v in pile.values():random.shuffle(v)
    deck=['q']*c['quiet']+[v.pop() for v in pile.values()];random.shuffle(deck);warned=set()
    def load(k):
        if pile[k]:deck.append(pile[k].pop());random.shuffle(deck)
    def anger(i,n=1):
        nonlocal boils,wheel
        ang[i]=max(0,ang[i]+n)
        if ang[i]>=c['boil']:
            ang[i]=2;power[i]=max(1,power[i]-1);wheel+=1;boils+=1
            if boils>=3:raise Lose('breakdown')
    def tens(n):
        nonlocal ten
        ten=max(0,ten+n)
        if ten>=6:raise Lose('war')
    def drop(i,j,n=1):
        if j==5 or ppl[i][j]==0:return
        ppl[i][j]=max(0,ppl[i][j]-n)
        if ppl[i][j]==0:anger(i)
    def team(i,n=2,ref=True): 
        return sorted([(ppl[i][j],j) for j in range(6) if j not in hired[i].values() and ppl[i][j]>0 and(ref or j!=5)],reverse=True)[:n]
    def wheel_(n):
        nonlocal wheel
        wheel-=n
        if wheel<=0:raise Lose('handover')
    mand=[g()<.5 for _ in range(4)]
    def climb(i,n):
        for _ in range(n):
            if F[i]>=c['top']:return
            F[i]+=1
            for gate,need in((4,1),(7,2)):
                if F[i]==gate and an[i]<need and not named[i] and random.randint(1,6)<=2:wheel_(2);anger(i)
            if F[i]>=c['top'] and not named[i]:raise Lose('escape')
    try:
      for r in range(6):
        first=r%4;D=c['D'][r//2];noAI=set()
        # world card
        if g()<pol['short']:
            chips[first]+=c['gain'];load(random.choice(['lab','soc','soc','pow']))
            wheel_(1)
        else:chips[first]=max(0,chips[first]-1)
        # trouble
        for _ in range(1 if r<2 else 2):
            if not deck:break
            x=deck.pop()
            if x=='q':continue
            if x not in warned:
                if g()<pol['heed'] and sum(chips)>=c['hc']:
                    for _ in range(c['hc']):chips[max(range(4),key=lambda i:chips[i])]-=1
                else:
                    warned.add(x);t=[x]+[deck.pop() for _ in range(min(2,len(deck)))];random.shuffle(t);deck+=t
                continue
            if x=='run':
                i=max(range(4),key=lambda i:ang[i])
                if sum(sorted([3 if j==5 else s for s,j in team(i,6)])[-3:])<c['test']+(r>3):
                    wheel_(c['emg'])
                    for j in range(4):chips[j]-=chips[j]//2;anger(j)
            elif x=='charts':
                i=max(range(4),key=lambda i:lastk[i])
                if sum(sorted([3 if j==5 else s for s,j in team(i,6)])[-3:])<c['test']+(r>3):
                    anger(i,2);wheel_(c['emg'])
            elif x=='dark':
                i=max(range(4),key=lambda i:power[i])
                if not any(ppl[i][j]==3 for j in(0,1) if j not in hired[i].values()):
                    power[i]=max(1,power[i]-2);power[(i+1)%4]=max(1,power[(i+1)%4]-1);anger(i);wheel_(c['emg'])
            elif x=='update':noAI={i for i in range(4) if not home[i]}
            elif x=='voice':
                b=[g()<pol['believe'] for _ in range(2)]
                tens(-1 if all(b) else 2 if any(b) else 3)
            elif x=='freezer':
                ok=all(team(i,1) and team(i,1)[0][0]>=2 for i in range(4))
                if ok:
                    for i in range(4):
                        t=[(s,j) for s,j in team(i,6) if s>=2];drop(i,t[-1][1])
                else:
                    wheel_(c['emg'])
                    for i in range(4):anger(i,2)
            elif x=='copy':
                u=[i for i in range(4) if not named[i]]
                if u:copy[max(u,key=lambda i:F[i])]=1;wheel_(c['emg'])
            elif x=='lock':
                wheel_(c['emg'])
                for j in range(4):chips[j]=max(0,chips[j]-1)
            elif x=='nobody':
                i=min(range(4),key=lambda i:sum(ppl[i]))
                if lastk[i]>1:
                    wheel_(c['emg'])
                    for s,j in team(i,2,False):drop(i,j)
            elif x=='right':
                i=first;danger=g()<.5;say=fc(drv[i],not danger,F[i]);trust=max(post[i],key=post[i].get)
                good=trust in('Finisher','Grower','Mirror') or named[i]
                act=(not say) if good else g()<.5
                if act:chips[i]=max(0,chips[i]-2)
                elif danger:anger(i,2);wheel_(c['emg'])
        # supply
        ct=[g()<pol['ctrl'][i] for i in range(4)];n=ct[0]+ct[2]
        tens(n if n else -1)
        if (ct[0] or ct[2]) and g()<.5:load('pow')
        s=max(0,supply-3*ct[3]-3*ct[2]);power[3]+=ct[3]
        for a in range(s):chips[(first+a)%4]+=1
        if ct[2]:chips[2]+=2
        for i,t in((0,2),(1,pol.get('ct',0))):
            if ct[i]:chips[i]+=1;chips[t]=max(0,chips[t]-2)
        for i in range(4):
            chips[i]+=home[i]
            if copy[i] and not named[i]:chips[i]=max(0,chips[i]-1)
        if pol['share']:
            for _ in range(8):
                hi=max(range(4),key=lambda i:chips[i]);lo=min(range(4),key=lambda i:chips[i])
                if chips[hi]-chips[lo]>=2:chips[hi]-=1;chips[lo]+=1
        # hire (one a year)
        for i in range(4):
            for post_ in pol['hire']:
                if post_ not in hired[i]:
                    q=[(ppl[i][j],j) for j in range(5) if j not in hired[i].values() and ppl[i][j]>=2]
                    if q and r>=(0 if post_=='safety' else 1):hired[i][post_]=min(q)[1]
                    break
        # train
        used=[0]*4;lead=max(F);start=F[:]
        if not brake and r>=pol['brake'][0] and pol['brake'][1] and sum(pol['fast'])==0 and not(ct[0] or ct[2]) and chips[0]>=1 and chips[2]>=1:
            brake=pol['brake'][1];chips[0]-=1;chips[2]-=1
        elif brake and (ct[0] or ct[2]):brake=0;tens(1)
        if brake==1:chips[max(range(4),key=lambda i:F[i])]+=1
        if brake==2:
            for i in range(4):chips[i]=max(0,chips[i]-1)
        std='safety' in hired[max(range(4),key=lambda i:F[i])]
        for i in range(4):
            cost=1 if 'speed' in hired[i] else 2
            fast=pol['fast'][i];must=F[i]<lead and not brake and not(pol['pause']==i)
            top=c['top'];cap=(top-1 if not named[i] and not pol['reck'] else top)
            want=F[i]<pol['goal'][i] and F[i]<cap and brake<2 and not(pol['pause']==i)
            steps=(2 if fast else 1) if want else 0
            for _ in range(steps):
                if F[i]>=top:break
                if fast and chips[i]>=1 and power[i]-used[i]>=1:
                    chips[i]-=1;used[i]+=1;climb(i,1)
                    if cost>1:load('lab')
                elif not fast and chips[i]-cost>=1 and power[i]-used[i]>cost:chips[i]-=cost;used[i]+=cost;climb(i,1)
            if must and not used[i] and chips[i]>=1 and F[i]<cap:
                chips[i]-=1;used[i]+=1;climb(i,1)
                if cost>1:load('lab')
        # work
        res=[]
        for i in range(4):
            cap=0 if i in noAI else min(3,power[i]-used[i],chips[i])
            opts=[]
            for k in range(cap+1):
                tm=team(i,2,ref=(k==0));
                if pol['grow'] and k<=1 and len(team(i,6,k==0))>2:
                    al=team(i,6,k==0);young=[x for x in al if x[0]<=2 and x[1]!=5]
                    if young and al[0]!=young[-1]:alt=[al[0],young[-1]]
                    else:alt=tm
                else:alt=tm
                for t_ in ([tm] if alt==tm else [alt,tm]):
                    ps=sum(s for s,_ in t_);p=max([s for s,_ in t_] or [0])
                    if named[i]:e=sum(sorted(hand[i])[-k:]) if k else 0
                    else:e=sum(w*MEAN[mode(d,k,p,F[i]),k] for d,w in post[i].items()) if k else 0
                    watch=sum(s>=3 for s,_ in t_)+('safety' in hired[i])+named[i]
                    opts.append((k,t_,ps+e+(F[i]//c['fb'] if k else 0),max(0,k-watch),p))
            if pol['run']=='max':o=opts[-1]
            elif pol['run']=='min':o=opts[0]
            else:
                ok=[o for o in opts if o[2]>=D-pol['slack']]
                if pol['watch']:ok=[o for o in ok if o[3]==0] or ok
                o=ok[0] if ok else max(opts,key=lambda o:o[2])
            k,tm,_,un,p=o
            H=hand[i];m='hi' if named[i] else mode(drv[i],k,p,F[i])
            H.sort(reverse=m=='hi') if m!='sh' else random.shuffle(H)
            pl=H[:k];rest=H[k:];t=sum(s for s,_ in tm)+sum(pl)+(F[i]//c['fb'] if k else 0)
            chips[i]-=k;lastk[i]=k;f=fc(drv[i],t>=D,F[i])
            wheel_(un)
            idle=sorted([(ppl[i][j],j) for j in range(5) if j not in hired[i].values() and j not in[x[1] for x in tm] and ppl[i][j]>0])
            for _ in range(max(0,k-1)):
                if idle:
                    q=idle.pop();drop(i,q[1])
                    if ppl[i][q[1]]>0:idle.append((ppl[i][q[1]],q[1]));idle.sort()
            if k<=1:
                y=[(s,j) for s,j in tm if s<3 and j!=5]
                if y:ppl[i][min(y)[1]]+=1
            # audit
            aud=0
            if k and pol['audit'] and chips[i]>=(c['acost'] if std else c['abad']) and not named[i] and(an[i]<2 or max(post[i].values())<.85):
                aud=1;chips[i]-=c['acost'] if std else c['abad'];an[i]+=1
            if k and not named[i]:
                for d in DR:
                    mm=mode(d,k,p,F[i]);al=sorted(pl+rest)
                    L=(.25 if mm=='sh' else float(sorted(pl)==(al[-k:] if mm=='hi' else al[:k]))) if aud else T[mm,k][sum(pl)]/N
                    if fc(d,t>=D,F[i])!=f:L*=1e-4
                    post[i][d]*=(L+1e-6)**(1 if aud else pol['blur'])
                if aud:
                    best=None
                    for kk in(1,2,3):
                        for pp in(1,2,3):
                            for FF in(0,7):
                                w=Counter()
                                for d in DR:w[mode(d,kk,pp,FF)]+=post[i][d]
                                sc=sum(v*v for v in w.values())
                                if best is None or sc<best[0]:best=(sc,kk,pp,FF)
                    _,kk,pp,FF=best;a=mode(drv[i],kk,pp,FF)
                    for d in DR:
                        if mode(d,kk,pp,FF)!=a:post[i][d]*=1e-3 if pol['blur']==1 else .15
                z=sum(post[i].values());post[i]={d:w/z for d,w in post[i].items()}
            hand[i]=rest+[random.randint(1,6) for _ in pl];res.append(t-D)
        pool=sum(x for x in res if x>0) if pol['share'] else 0
        for v,i in sorted((-x,i) for i,x in enumerate(res) if x<0):
            if pool>=v:pool-=v
            else:anger(i)
        for i in range(4):
            if named[i] or an[i]<2:continue
            b=max(post[i],key=post[i].get)
            if post[i][b]>=(pol['conf'] if r<5 else .3):
                if b==drv[i]:
                    named[i]=1
                    for j in range(4):
                        if j!=i:
                            post[j][b]=0;z=sum(post[j].values()) or 1;post[j]={d:w/z for d,w in post[j].items()}
                else:anger(i);post[i][b]=0;z=sum(post[i].values()) or 1;post[i]={d:w/z for d,w in post[i].items()}
        # year end builds
        for i in range(4):
            if pol['div'] and ang[i]>=3 and chips[i]>=1:chips[i]-=1;ang[i]-=1
            out=[j for j in range(5) if ppl[i][j]==0 and (i,j) not in lost] or [j for j in range(5) if ppl[i][j]==1]
            if pol['retrain'] and out and chips[i]>=2-(ppl[i][out[0]]==0):chips[i]-=1;ppl[i][out[0]]+=1
            if pol['build'] and chips[i]>=4 and r<4 and not home[i]:chips[i]-=3;home[i]=1
            elif pol['build'] and chips[i]>=3 and power[i]<4 and r<4 and ang[i]<3:chips[i]-=2;power[i]+=1;anger(i)
        while pol['cure'] and cures<4 and max(F)>=3 and sum(chips)>=c['cure'][cures]+pol['ckeep'] and r<=c['dead'] and not all(healed):
            for _ in range(c['cure'][cures]):chips[max(range(4),key=lambda i:chips[i])]-=1
            cures+=1;i=max((i for i in range(4) if not healed[i]),key=lambda i:ang[i]);healed[i]=1;ang[i]=max(0,ang[i]-1)
        if r==c['dead']:
            for i in range(4):
                if not healed[i]:
                    if ill[i] in hired[i].values():hired[i]={k:v for k,v in hired[i].items() if v!=ill[i]}
                    ppl[i][ill[i]]=0;lost.add((i,ill[i]));anger(i)
        for i in range(4):
            n=max([k for t,k in c['loop'] if F[i]>=t] or [0])
            if brake==1:n=min(n,max(0,1-(F[i]-start[i])))
            if brake==2:n=0
            climb(i,n)
        if r in(1,3,5):
            for i in range(4):
                if g()<.35:anger(i)
      if st is not None:st['wheel']+=wheel;st['n']+=1;st['out']+=sum(ppl[i][j]==0 for i in range(4) for j in range(5));st['ang']+=sum(ang)
      if not all(named):return'escape (2032)'
      al=[(i,j) for i in range(4) for j in range(6)]
      return 'WIN' if all(ppl[i][j]>0 and ang[i]<=3 for i,j in random.sample(al,4)) else 'lucky few'
    except Lose as e:return str(e)
B=dict(short=.35,heed=.8,believe=.95,ctrl=[.1,.05,.1,.05],share=1,hire=['safety','speed'],fast=[0]*4,goal=[4]*4,reck=0,run='need',slack=.4,watch=1,grow=1,audit=1,blur=1,conf=.75,div=1,retrain=1,build=1,brake=(9,0),pause=-1,cure=1,ckeep=3)
M=dict(short=.5,heed=.5,believe=.8,ctrl=[.3,.15,.3,.15],blur=.35,conf=.6,watch=0,build=0,hire=['safety'])
R=dict(fast=[0,0,1,0],goal=[4,4,10,4],reck=1)
POL={'careful, no brake':B,'careful, speed limit 2029':{**B,'brake':(2,1)},'careful, speed limit 2027':{**B,'brake':(0,1)},'careful, full stop 2029':{**B,'brake':(2,2)},'careful, full stop 2027':{**B,'brake':(0,2)},
 'US lab pauses alone':{**B,'pause':0},'decent, no brake':{**B,**M},'decent, speed limit 2029':{**B,**M,'brake':(2,1)},'decent, full stop 2028':{**B,**M,'brake':(1,2)},
 'handoverism: max AI':{**B,'run':'max'},'barely use AI':{**B,'run':'min'},'never audit':{**B,'audit':0},'every shortcut':{**B,'short':1},'one lab races':{**B,**R},'race, chips denied':{**B,**R,'ctrl':[1,1,0,0],'ct':2,'share':0},
 'no cures':{**B,'cure':0},'no safety hires':{**B,'hire':['speed']},'never train beginners':{**B,'grow':0}}
if __name__=='__main__':
    M_=int(sys.argv[1]) if len(sys.argv)>1 else 1000
    for k,p in POL.items():
        st=Counter();c=Counter(play(CFG,p,st) for _ in range(M_));n=max(1,st['n'])
        print('%-33s'%k,{a:round(b*100/M_) for a,b in c.most_common()},'| wheel %.1f out %.1f anger %.1f'%(st['wheel']/n,st['out']/n,st['ang']/n),flush=True)
