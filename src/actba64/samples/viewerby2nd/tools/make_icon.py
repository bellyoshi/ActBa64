"""viewerby2nd.ico と Store 用のロゴ（store/assets）を描く。  python tools/make_icon.py"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def draw(n):
    """n x n の絵: 手前に小さい操作画面、後ろに大きいスクリーン"""
    k = 8
    s = n * k
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def box(x0, y0, x1, y1, r, fill):
        d.rounded_rectangle([v * s for v in (x0, y0, x1, y1)], radius=r * s, fill=fill)

    box(0.04, 0.06, 0.96, 0.70, 0.06, (24, 58, 110, 255))       # スクリーンの枠
    box(0.10, 0.12, 0.90, 0.64, 0.02, (76, 160, 255, 255))      # スクリーン
    d.polygon([(0.46 * s, 0.22 * s), (0.46 * s, 0.50 * s), (0.70 * s, 0.36 * s)], fill="white")
    box(0.02, 0.46, 0.50, 0.84, 0.05, (255, 255, 255, 255))     # 操作画面の縁取り
    box(0.05, 0.49, 0.47, 0.81, 0.04, (40, 44, 52, 255))
    box(0.09, 0.53, 0.43, 0.77, 0.01, (255, 196, 61, 255))
    box(0.20, 0.81, 0.32, 0.90, 0.0, (40, 44, 52, 255))         # 脚
    box(0.13, 0.88, 0.39, 0.94, 0.02, (40, 44, 52, 255))
    return im.resize((n, n), Image.LANCZOS)


def main():
    sizes = [16, 20, 24, 32, 40, 48, 64, 256]
    pics = [draw(n) for n in sizes]
    pics[-1].save(os.path.join(ROOT, "viewerby2nd.ico"), sizes=[(n, n) for n in sizes], append_images=pics[:-1])
    out = os.path.join(ROOT, "store", "assets")
    os.makedirs(out, exist_ok=True)
    draw(300).save(os.path.join(out, "ListingLogo300.png"))
    # MSIX のロゴ。拡大率ごとの絵と、タスクバーに出す背景なしの絵（makepri が選べる名前にする）
    for name, n in (("StoreLogo", 50), ("Square44x44Logo", 44), ("Square150x150Logo", 150)):
        for scale in (100, 200, 400):
            logo(n * scale // 100, 0.66 if n == 150 else 1.0).save(os.path.join(out, "%s.scale-%d.png" % (name, scale)))
    for n in (16, 24, 32, 48, 256):
        for form in ("", "_altform-unplated", "_altform-lightunplated"):
            draw(n).save(os.path.join(out, "Square44x44Logo.targetsize-%d%s.png" % (n, form)))


def logo(n, part):
    """n x n の真ん中に、part の割合の大きさで絵を置く（タイルは余白を取る）"""
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = round(n * part)
    im.paste(draw(m), ((n - m) // 2, (n - m) // 2))
    return im


main()
