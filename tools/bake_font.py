"""Atlas de fontes: font.bin = [nFontes] + por fonte: altura, ascendente, 256 glifos (x,y,w,h,ox,oy,adv) + atlas A8 único."""
from PIL import Image,ImageDraw,ImageFont
import struct,sys
S='/usr/share/fonts/liberation/'
F=[(S+'LiberationSerif-Italic.ttf',30),(S+'LiberationMono-Regular.ttf',26),(S+'LiberationSerif-Regular.ttf',118),(S+'LiberationSerif-Regular.ttf',40)]
W=2048;H=1024;A=Image.new('L',(W,H));D=ImageDraw.Draw(A);x=y=2;row=0;out=[struct.pack('<3I',len(F),W,H)]
for path,sz in F:
    f=ImageFont.truetype(path,sz);asc,desc=f.getmetrics();g=b''
    for c in range(256):
        ch=chr(c)
        if c<32 or 127<=c<160: g+=struct.pack('<7h',0,0,0,0,0,0,0);continue
        l,t,r,b=f.getbbox(ch);w,h=max(0,r-l),max(0,b-t)
        if x+w+2>W: x=2;y+=row+2;row=0
        assert y+h<H
        if w and h: D.text((x-l,y-t),ch,255,font=f)
        g+=struct.pack('<7h',x,y,w,h,l,t,round(f.getlength(ch)));x+=w+2;row=max(row,h)
    out.append(struct.pack('<2I',sz,asc)+g)
open(sys.argv[1],'wb').write(b''.join(out)+A.tobytes());print('fonte ok, altura usada',y+row)
