from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'figures'; OUT.mkdir(exist_ok=True)
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
INK='#173044'; MUTED='#526979'; TEAL='#107c73'; ORANGE='#ba602e'; LINE='#d6e2e8'; BG='#f3f7f8'
def font(s):return ImageFont.truetype(FONT,s,index=0)
def text(d,xy,s,size=28,color=INK,anchor=None):d.text(xy,s,font=font(size),fill=color,anchor=anchor)
def rect(d,box,fill='white',outline=LINE,r=15):d.rounded_rectangle(box,r,fill=fill,outline=outline,width=2)
def route(m,one=0):
    im=Image.new('RGB',(1200,700),BG);d=ImageDraw.Draw(im)
    text(d,(55,35),'測定結果は古典ビットの文字列',43);text(d,(55,100),'測定先を変えると、同じ量子状態でも文字列が変わる',28,MUTED)
    rect(d,(50,165,570,590));rect(d,(630,165,1150,590));text(d,(85,190),'量子ビット（回路図の順）',30);text(d,(665,190),'古典ビット（文字列の順）',30)
    c=[0]*3;c[m[one]]=1
    for q in range(3):
        y=290+110*q; yy=290+110*(2-m[q]);col=TEAL if q==one else '#a5b6c1';d.line((340,y,860,yy),fill=col,width=7 if q==one else 3)
    for q in range(3):
        y=290+110*q;rect(d,(95,y-32,340,y+32),fill='#dcefe9' if q==one else BG);text(d,(218,y),f'q{q} = {int(q==one)}',34,TEAL if q==one else INK,'mm')
    for j in range(3):
        i=2-j;y=290+110*j;rect(d,(860,y-32,1100,y+32),fill='#dcefe9' if c[i] else BG);text(d,(980,y),f'c{i} = {c[i]}',34,TEAL if c[i] else INK,'mm')
    text(d,(60,624),'測定先 q0,q1,q2 → c'+',c'.join(str(i) for i in m),24,MUTED);text(d,(1135,624),'counts: '+''.join(map(str,c[::-1])),34,TEAL,'ra')
    return im
route([0,1,2]).save(OUT/'01_mapping.png');route([2,0,1]).save(OUT/'02_permuted.png')
frames=[route(m,q) for m in ([0,1,2],[2,0,1]) for q in range(3)]
frames[0].save(OUT/'04_onehot.gif',save_all=True,append_images=frames[1:],duration=1200,loop=0,optimize=True)
a=json.loads((ROOT/'verification/demo_correct.json').read_text());b=json.loads((ROOT/'verification/demo_wrong.json').read_text())
im=Image.new('RGB',(1200,800),BG);d=ImageDraw.Draw(im);text(d,(50,35),'左右を間違えても、集計はそれらしく見える',40);text(d,(50,99),'合成1,000ショット：同じ counts を二つの規約で読む',27,MUTED)
rect(d,(50,155,1150,555));text(d,(83,180),'各ビットが1になる割合',33);rect(d,(680,180,710,208),TEAL,TEAL,4);text(d,(720,178),'正しい読み方',23);rect(d,(895,180,925,208),ORANGE,ORANGE,4);text(d,(935,178),'逆読み',23)
for i in range(3):
    y=270+i*95;text(d,(105,y+28),f'q{i}',34,INK,'mm')
    for j,(v,col) in enumerate([(a['p1'][i],TEAL),(b['p1'][i],ORANGE)]):
        yy=y+35*j;rect(d,(180,yy,960,yy+23),'#eef3f6','#eef3f6',4)
        if v:rect(d,(180,yy,180+780*v,yy+23),col,col,4)
        text(d,(990,yy+12),f'{v*100:.0f}%',26,col,'lm')
rect(d,(50,580,1150,750));text(d,(84,600),'1の個数の分布は両方とも同じ',32);text(d,(84,655),'0個：50　　1個：600　　2個：350　　3個：0',30,INK);text(d,(84,708),'全励起数だけでは、ビット順序の間違いを発見できない。',24,MUTED)
im.save(OUT/'03_wrong_read.png')
