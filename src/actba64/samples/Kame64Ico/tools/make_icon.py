# Kame64Ico.ico を作る（亀のアイコン。16 は線を太くした簡略版、32 / 48 は BMP、256 は PNG で入れる）
#   python tools/make_icon.py .     （Kame64Ico.ico と preview.png をそのフォルダへ書く）
# 要るもの: Pillow
import math, struct, sys
from PIL import Image, ImageDraw
out = sys.argv[1]
N = 512
def hexpts(cx, cy, r, rot=0):
    return [(cx + r*math.cos(math.radians(60*i+rot)), cy + r*math.sin(math.radians(60*i+rot))) for i in range(6)]
def draw():
    im = Image.new('RGBA', (N, N), (0,0,0,0)); d = ImageDraw.Draw(im)
    skin, skinD = (120,200,110,255), (50,110,55,255)
    ol = (30,60,35,255)
    # flippers (diagonals) and tail, under the shell
    for (x,y,ang) in [(120,170,-40),(392,170,40),(130,380,40),(382,380,-40)]:
        e = Image.new('RGBA',(N,N),(0,0,0,0)); ed = ImageDraw.Draw(e)
        ed.ellipse((x-62,y-38,x+62,y+38), fill=skin, outline=ol, width=12)
        e = e.rotate(-ang, center=(x,y)); im.alpha_composite(e)
    d.polygon([(232,430),(280,430),(256,482)], fill=skin, outline=ol, width=10)
    # head (top) with goggles
    d.ellipse((176,22,336,170), fill=skin, outline=ol, width=12)
    d.rectangle((182,70,330,108), fill=(60,140,220,255))
    d.ellipse((196,62,250,116), fill=(150,215,255,255), outline=ol, width=8)
    d.ellipse((262,62,316,116), fill=(150,215,255,255), outline=ol, width=8)
    d.ellipse((214,80,232,98), fill=ol); d.ellipse((280,80,298,98), fill=ol)
    # shell
    d.ellipse((86,112,426,452), fill=(205,170,80,255), outline=ol, width=14)   # rim
    d.ellipse((118,144,394,420), fill=(40,130,70,255))
    # hexagon plates
    cx, cy, r = 256, 282, 58
    plates = [(0,0)] + [(math.cos(math.radians(60*i+30))*r*1.75, math.sin(math.radians(60*i+30))*r*1.75) for i in range(6)]
    for (dx,dy) in plates:
        d.polygon(hexpts(cx+dx, cy+dy, r*0.92), fill=(95,185,105,255), outline=(25,85,45,255), width=8)
    return im
def draw_small():
    im = Image.new('RGBA', (N, N), (0,0,0,0)); d = ImageDraw.Draw(im)
    skin = (120,210,110,255); ol = (25,55,30,255)
    for (x,y) in [(96,160),(416,160),(96,380),(416,380)]:
        d.ellipse((x-70,y-56,x+70,y+56), fill=skin, outline=ol, width=34)
    d.ellipse((160,0,352,176), fill=skin, outline=ol, width=34)
    d.rectangle((168,58,344,110), fill=(60,140,230,255))
    d.ellipse((56,110,456,510), fill=ol)
    d.ellipse((96,150,416,470), fill=(40,140,70,255))
    d.polygon(hexpts(256, 310, 104), fill=(120,210,120,255))
    return im
big = draw()
small = draw_small()
sizes = [16, 32, 48, 256]
imgs = {s: (small if s == 16 else big).resize((s,s), Image.LANCZOS) for s in sizes}
# preview
pv = Image.new('RGBA', (16*8+32*4+48*3+256+60, 260), (240,240,240,255)); x = 10
for s, z in [(16,8),(32,4),(48,3),(256,1)]:
    pv.alpha_composite(imgs[s].resize((s*z,s*z), Image.NEAREST), (x, 2)); x += s*z + 10
pv.save(out + '/preview.png')
def bmp_entry(img):
    s = img.size[0]; px = img.load()
    xor = bytearray()
    for y in range(s-1,-1,-1):
        for x in range(s):
            r,g,b,a = px[x,y]; xor += bytes((b,g,r,a))
    rowb = ((s + 31)//32)*4; andm = bytearray()
    for y in range(s-1,-1,-1):
        row = bytearray(rowb)
        for x in range(s):
            if px[x,y][3] < 128: row[x//8] |= 0x80 >> (x%8)
        andm += row
    hdr = struct.pack('<IiiHHIIiiII', 40, s, s*2, 1, 32, 0, len(xor)+len(andm), 0,0,0,0)
    return hdr + bytes(xor) + bytes(andm)
ents = [(s, bmp_entry(imgs[s])) for s in [16,32,48]]
ents.append((256, None))
import io
b = io.BytesIO(); imgs[256].save(b, 'PNG'); png = b.getvalue()
ents[-1] = (256, png)
off = 6 + 16*len(ents); hdr = struct.pack('<HHH', 0, 1, len(ents)); body = b''
for s, data in ents:
    hdr += struct.pack('<BBBBHHII', s % 256, s % 256, 0, 0, 1, 32, len(data), off + len(body)); body += data
open(out + '/Kame64Ico.ico', 'wb').write(hdr + body)
print('ok', len(hdr+body))
