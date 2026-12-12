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
        if r in (2,) or (r==1 and c>=5) or (r==4 and c>=10) or (r==5 and c>=9):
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

# ビット（5.jpg）とバクスビー（6.jpg）: 3x4 の飛ぶ絵。背景は外から塗りつぶしでつながった所だけ抜く
from PIL import ImageDraw
def flood_mask(crop, bg, thr):
    a=np.asarray(crop).astype(int)
    near=(np.abs(a-np.array(bg)).sum(2)<=thr)
    m=Image.fromarray(np.where(near,255,0).astype(np.uint8)).copy()  # copy: fromarray の画像は floodfill が効かない
    w,h=m.size
    for x in range(0,w,4):
        for y in (0,h-1):
            if m.getpixel((x,y))==255: ImageDraw.floodfill(m,(x,y),128,thresh=0)
    for y in range(0,h,4):
        for x in (0,w-1):
            if m.getpixel((x,y))==255: ImageDraw.floodfill(m,(x,y),128,thresh=0)
    return np.asarray(m)==128
def flood_resize(crop,bg,thr,size):
    a=np.asarray(crop).copy()
    m=flood_mask(crop,bg,thr)
    rgba=np.dstack([a,np.where(m,0,255).astype(np.uint8)])
    r=np.asarray(Image.fromarray(rgba).resize(size,Image.LANCZOS)).astype(int)
    o=np.where((r[:,:,3]<128)[:,:,None],np.array(KEY),r[:,:,:3])
    return Image.fromarray(np.clip(o,0,255).astype(np.uint8))
def fly_sheet(fn, xs, cw, size, outname):
    src=Image.open(fn).convert('RGB')
    bg=src.getpixel((5,5))
    ys=[106,292,478,661]
    W,H=size
    sh=Image.new('RGB',(3*W,4*H),KEY)
    for r,y in enumerate(ys):
        for c,x in enumerate(xs):
            crop=src.crop((x-cw//2,y-93,x+cw//2,y+93))
            sh.paste(flood_resize(crop,bg,45,(W,H)),(c*W,r*H))
    sh.save(out+'/'+outname)
    return src
s5=fly_sheet('5.jpg',[251,671,1099],164,(44,50),'bit_fly.bmp')
s6=fly_sheet('6.jpg',[251,671,1091],228,(72,59),'bak_fly.bmp')
# 会話の顔 128x128（正面の絵の上半分）
fc=Image.new('RGB',(256,128))
fc.paste(s5.crop((671-80,12,671+80,172)).resize((128,128),Image.LANCZOS),(0,0))
fc.paste(s6.crop((671-90,8,671+90,188)).resize((128,128),Image.LANCZOS),(128,0))
fc.save(out+'/buddy_face.bmp')
