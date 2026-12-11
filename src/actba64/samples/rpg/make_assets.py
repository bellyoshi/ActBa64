# make_assets.py - rpg の BMP（assets/）を元画像から作る
# 使い方: 元画像 1.webp（顔 4x3）2.webp（UI 枠）3.webp（タイル 12x6）4.webp（歩き 3x4）のあるフォルダーで
#   python make_assets.py <samples/rpg/assets>
# 背景はマゼンタ (255,0,255) にして、TransparentBlt で抜く
import sys
from PIL import Image; import numpy as np
out=sys.argv[1]
KEY=(255,0,255)
T=48
def keyout(im,bg,thr):
    a=np.asarray(im.convert('RGB')).astype(int)
    d=np.abs(a-np.array(bg)).sum(2)
    return d<=thr
def keyed_resize(im,bg,thr,size):
    # build RGBA, resize, then hard-threshold alpha onto magenta
    a=np.asarray(im.convert('RGB')).copy()
    m=keyout(im,bg,thr)
    rgba=np.dstack([a,np.where(m,0,255).astype(np.uint8)])
    r=Image.fromarray(rgba,'RGBA').resize(size,Image.LANCZOS)
    r=np.asarray(r).astype(int)
    al=r[:,:,3]
    rgb=r[:,:,:3]
    # un-premultiply-ish: pixels with partial alpha keep colour; cut at 128
    o=np.where((al<128)[:,:,None],np.array(KEY),rgb)
    o=np.clip(o,0,255).astype(np.uint8)
    # avoid accidental magenta
    return Image.fromarray(o,'RGB')
# tiles
src=Image.open('3.webp').convert('RGB')
cx=[60,171,283,394,504,615,727,838,949,1060,1171,1282]
cy=[72,194,317,439,561,683]
bg=(23,28,38)
sheet=Image.new('RGB',(12*T,6*T),KEY)
for r,y in enumerate(cy):
    for c,x in enumerate(cx):
        box=(x-52,y-53,x+52,y+53)
        crop=src.crop(box)
        if r in (2,) or (r==1 and c>=9) or (r==4 and c>=10) or (r==5 and c>=9):
            t=keyed_resize(crop,bg,40,(T,T))
        else:
            t=crop.crop((2,2,102,104)).resize((T,T),Image.LANCZOS)
        sheet.paste(t,(c*T,r*T))
sheet.save(out+'/tiles.bmp')
# walk sprites
src=Image.open('4.webp').convert('RGB')
SW,SH=48,64
xs=[448,671,896]; ys=[99,286,472,658]
sh=Image.new('RGB',(3*SW,4*SH),KEY)
for r,y in enumerate(ys):
    for c,x in enumerate(xs):
        crop=src.crop((x-66,y-88,x+66,y+88))
        sh.paste(keyed_resize(crop,(49,49,49),24,(SW,SH)),(c*SW,r*SH))
sh.save(out+'/akutoba_walk.bmp')
# faces
src=Image.open('1.webp').convert('RGB')
FW=128
fx=[188,448,705,975]; fy=[185,460,710]
fs=Image.new('RGB',(4*FW,3*FW))
for r,y in enumerate(fy):
    for c,x in enumerate(fx):
        crop=src.crop((x-118,y-125,x+118,y+111))
        fs.paste(crop.resize((FW,FW),Image.LANCZOS),(c*FW,r*FW))
fs.save(out+'/akutoba_face.bmp')
# ui: message window and small button
src=Image.open('2.webp').convert('RGB')
for yy in range(76,111):
    c=src.getpixel((330,yy))
    for xx in range(234,326): src.putpixel((xx,yy),c)
src.crop((180,62,1164,292)).resize((752,176),Image.LANCZOS).save(out+'/ui_msg.bmp')
src.crop((180,328,944,540)).resize((560,155),Image.LANCZOS).save(out+'/ui_panel.bmp')
src.crop((180,578,378,636)).resize((160,47),Image.LANCZOS).save(out+'/ui_button.bmp')
