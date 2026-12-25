# sons de chuva e água feitos por síntese (ruído filtrado): nada é baixado
import numpy as np, wave
SR=44100;R=np.random.default_rng(7)
def filt(x,lo,hi):
    X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);X*=1/(1+(f/hi)**4)*(1-1/(1+(f/lo)**4)) if lo>0 else 1/(1+(f/hi)**4);return np.fft.irfft(X,len(x))
def save(n,x,peak):
    x=np.atleast_2d(x);x=x/np.abs(x).max()*peak;d=(x.T*32767).astype('<i2')
    with wave.open(f'assets/audio/{n}.wav','wb') as w: w.setnchannels(x.shape[0]);w.setsampwidth(2);w.setframerate(SR);w.writeframes(d.tobytes())
N=SR*14;out=[]
for c in range(2): # a FFT é circular, então o laço fecha sem estalo
    base=filt(R.normal(size=N),500,7000)*.5+filt(R.normal(size=N),120,900)*.35
    drops=np.zeros(N)
    for _ in range(5200): drops[R.integers(N)]+=R.random()**5*26*R.choice([-1,1])
    d=filt(drops,900,6500);fat=np.zeros(N)
    for _ in range(150):
        i=R.integers(N);k=int(SR*.045);t=np.arange(k)/SR;f=R.uniform(500,1500);s=np.sin(2*np.pi*(f*t+f*5*t*t))*np.exp(-t*95)*R.random()**2*1.6;fat[(i+np.arange(k))%N]+=s
    out.append(base*.55+d*.8+fat*.5)
save('rain',np.array(out),.8)
for n in range(3):
    k=int(SR*.55);t=np.arange(k)/SR;x=filt(R.normal(size=k),300,3800+500*n)*np.exp(-t*(11-n))*(1-np.exp(-t*220))
    for _ in range(16):
        i=int(R.uniform(.02,.33)*SR);m=min(k-i,int(SR*.05));u=np.arange(m)/SR;f=R.uniform(320,1100);x[i:i+m]+=np.sin(2*np.pi*(f*u+f*7*u*u))*np.exp(-u*80)*R.uniform(.05,.30)
    save(f'splash{n}',x*np.minimum(1,(k-np.arange(k))/2000),.8)
