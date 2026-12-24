import numpy as np,re,datetime as dt
def rd(f): return np.array([tuple(map(float,x.split())) for x in re.split(r'[|\n]',open(f).read().strip())])
def lr(y): 
    b,a=np.polyfit(np.arange(len(y)),y,1); return a+b*(len(y)-1)
end=dt.date(2026,12,24)
def rapor(ad,A,N=300):
    H,L=A[:,0],A[:,1];n=len(H);bas=end-dt.timedelta(days=n-1);print(ad,'n',n,'ilk',bas)
    p=None
    for e in range(N,n+1):
        m,k=lr(H[e-N:e]),lr(L[e-N:e]);s=m>k;g=bas+dt.timedelta(days=e-1)
        if p is not None and s!=p: print('  ',g,'TURUNCU' if s else 'YESIL',round(m,5),round(k,5))
        if e in(N,n): print('  ',g,'mavi',round(m,5),'kirmizi',round(k,5),'fark',round(m-k,5))
        p=s
S=np.vstack([rd('strk0.txt'),rd('strk.txt')[:,:2]]);rapor('STRK',S);rapor('CYBER gunluk',rd('cyb.txt'))
# STRK turuncu öncesi/sonrası fark serisi
H,L=S.T;bas=end-dt.timedelta(days=len(H)-1)
for e in range(300,320): pass
i0=(dt.date(2026,9,17)-bas).days
for i in range(max(i0-6,299),i0+4): print(bas+dt.timedelta(days=i),round(lr(H[i-299:i+1])-lr(L[i-299:i+1]),6),'aralik%',round((H[i]/L[i]-1)*100,1))
print('--- neden kesti?')
R=H-L;N=300;x=np.arange(N);w=1/N+(N-1-x.mean())*(x-x.mean())/((x-x.mean())**2).sum()
print('agirlik en eski',round(w[0],5),'en yeni',round(w[-1],5),'sifir gecis bar',int(np.argmax(w>0)))
g=lambda d:(d-bas).days
i=g(dt.date(2026,9,17));j=g(dt.date(2026,9,15))
print('fark degisim',(w*R[i-299:i+1]).sum()-(w*R[j-299:j+1]).sum())
print('cikan 2 mum katkisi',-(w[:2]*R[j-299:j-297]).sum(),'araliklar',R[j-299:j-297],'giren 2 mum',(w[-2:]*R[i-1:i+1]).sum())
# eski mumlar sıradan (medyan) olsaydı ne zaman keserdi
