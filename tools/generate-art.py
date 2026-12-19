#!/usr/bin/env python3
"""Generate original dark badge artwork for Premium Badge Flow.
Shield/crest with 45-degree cut corner top-right (FED family mark).
No GitHub lookalikes, no emoji circles. Run: python3 tools/generate-art.py
"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

def font(p, s): return ImageFont.truetype(p, s)

def vgrad(w, h, top, bottom):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i]-top[i])*t) for i in range(3)))
    return img

def grain(img, amount=14, seed=7):
    random.seed(seed)
    px = img.load(); w, h = img.size
    for _ in range(w*h//18):
        x, y = random.randrange(w), random.randrange(h)
        r, g, b = px[x, y][:3]
        n = random.randint(-amount, amount)
        px[x, y] = (max(0,min(255,r+n)), max(0,min(255,g+n)), max(0,min(255,b+n))) + px[x,y][3:]
    return img

def shield_pts(cx, cy, w, h):
    """Vertical shield, cut corner top-right, pointed base."""
    x0, x1, y0, y1 = cx-w/2, cx+w/2, cy-h/2, cy+h/2
    cut = w*0.22
    return [(x0, y0), (x1-cut, y0), (x1, y0+cut), (x1, cy+h*0.12),
            (cx, y1), (x0, cy+h*0.12)]

def draw_shield(base, cx, cy, w, h, edge, face_top, face_bot, glyph, glyph_color, label=None, sub=None):
    layer = Image.new("RGBA", base.size, (0,0,0,0))
    d = ImageDraw.Draw(layer)
    # glow
    for i in range(6, 0, -1):
        d.polygon(shield_pts(cx, cy, w+i*7, h+i*7), fill=edge+(10,))
    d.polygon(shield_pts(cx, cy, w, h), fill=edge+(255,))
    d.polygon(shield_pts(cx, cy, w*0.90, h*0.92), fill=face_top+(255,))
    d.polygon(shield_pts(cx, cy+h*0.03, w*0.78, h*0.80), fill=face_bot+(255,))
    d.polygon(shield_pts(cx, cy, w*0.90, h*0.92), outline=(255,255,255,60), width=2)
    # diagonal sheen
    sheen = Image.new("RGBA", base.size, (0,0,0,0)); sd = ImageDraw.Draw(sheen)
    sd.polygon([(cx-w*0.45, cy-h*0.46),(cx-w*0.05, cy-h*0.46),(cx-w*0.38, cy+h*0.30),(cx-w*0.45, cy+h*0.10)], fill=(255,255,255,26))
    mask = Image.new("L", base.size, 0); ImageDraw.Draw(mask).polygon(shield_pts(cx, cy, w*0.90, h*0.92), fill=255)
    layer.alpha_composite(Image.composite(sheen, Image.new("RGBA", base.size, (0,0,0,0)), mask))
    d = ImageDraw.Draw(layer)
    gf = font(BOLD, int(w*0.42))
    d.text((cx, cy-h*0.15), glyph, font=gf, fill=glyph_color+(255,), anchor="mm",
           stroke_width=max(2,int(w*0.012)), stroke_fill=(0,0,0,180))
    if label:
        lf = font(BOLD, max(13, int(w*0.105)))
        # shrink to fit
        while d.textlength(label, font=lf) > w*0.66 and lf.size > 10:
            lf = font(BOLD, lf.size-2)
        d.text((cx, cy+h*0.13), label, font=lf, fill=(245,240,230,255), anchor="mm")
    if sub:
        sf=font(MONO, max(11,int(w*0.07)))
        while d.textlength(sub, font=sf) > w*0.62 and sf.size>9: sf=font(MONO, sf.size-2)
        d.text((cx, cy+h*0.23), sub, font=sf, fill=edge+(255,), anchor="mm")
    base.alpha_composite(layer)
    return base

GOLD=(232,184,75); VIOLET=(167,110,255); CYAN=(64,210,235); GREEN=(74,222,128)
BONE=(232,224,204); RED=(224,49,49); STEEL=(70,78,92)

# ---------- hero banner ----------
hero = vgrad(1600, 900, (16,10,22), (5,5,10)).convert("RGBA")
d = ImageDraw.Draw(hero)
# radial-ish glows + grid
for cx, cy, r, col in [(1250,300,520,(120,30,40)), (300,760,460,(60,30,110)), (820,120,380,(20,70,90))]:
    glow = Image.new("RGBA", hero.size, (0,0,0,0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([cx-r,cy-r,cx+r,cy+r], fill=col+(70,))
    hero.alpha_composite(glow.filter(ImageFilter.GaussianBlur(140)))
d = ImageDraw.Draw(hero)
for x in range(0, 1600, 80): d.line([(x,0),(x,900)], fill=(30,28,42,255))
for y in range(0, 900, 80): d.line([(0,y),(1600,y)], fill=(30,28,42,255))
# big shield right, smaller flanking
draw_shield(hero, 1180, 430, 430, 540, GOLD, (38,30,14), (14,12,8), "★", GOLD, "FED FOUNDER", "LEGENDARY · 600 XP")
draw_shield(hero, 845, 590, 210, 265, VIOLET, (30,18,48), (12,8,22), "◆", VIOLET, "FED INSIDER", "EPIC")
draw_shield(hero, 1475, 650, 185, 235, CYAN, (10,34,44), (6,16,24), "●", CYAN, "SUBSCRIBER", "RARE")
d = ImageDraw.Draw(hero)
d.text((80,150), "PREMIUM", font=font(BOLD,118), fill=(250,246,238,255))
d.text((80,275), "BADGE FLOW", font=font(BOLD,118), fill=RED+(255,))
d.rectangle([84,420,300,428], fill=GOLD+(255,))
for i, line in enumerate(["Free badges earn the habit.", "Achievements earn the identity.",
                          "The trial earns the trust.", "Premium earns the name."]):
    d.text((84, 465+i*52), line, font=font(REG,36), fill=(214,208,196,255))
d.text((84, 710), "134 BADGES  ·  125 FREE  ·  9 PREMIUM  ·  13,355 XP", font=font(MONO,30), fill=GOLD+(255,))
d.text((84, 760), "One profile. One XP ledger. Every FED surface.", font=font(REG,28), fill=(150,146,160,255))
grain(hero.convert("RGB"), 10).save(ASSETS/"hero-banner.jpg", quality=90)

# ---------- flow diagram ----------
flow = vgrad(1600, 560, (14,12,24), (6,6,12)).convert("RGBA")
stages = [("1","FREE\nBADGES","125 badges\nfree forever",BONE),("2","ACHIEVE-\nMENTS","XP · levels\nstreaks · rarity",GREEN),
          ("3","FREE\nTRIAL","taste premium\nno card games*",CYAN),("4","PREMIUM","9 badges\nname + showcase",VIOLET),
          ("5","SUBSCRIBER\n/ DONATOR","one checkout\nfedpromptly.com/shop",GOLD)]
d = ImageDraw.Draw(flow)
for i,(num,title,desc,col) in enumerate(stages):
    cx = 175 + i*315
    draw_shield(flow, cx, 215, 215, 270, col, (26,24,36), (10,10,16), num, col)
    d = ImageDraw.Draw(flow)
    d.multiline_text((cx,395), title, font=font(BOLD,30), fill=(245,240,230,255), anchor="ma", align="center", spacing=2)
    d.multiline_text((cx,478), desc, font=font(REG,22), fill=(168,164,180,255), anchor="ma", align="center", spacing=3)
    if i < 4:
        ax = cx+128
        d.line([(ax,215),(ax+58,215)], fill=(200,190,170,255), width=6)
        d.polygon([(ax+58,200),(ax+86,215),(ax+58,230)], fill=(200,190,170,255))
d.text((800,28), "THE FLOW — EVERY STEP EARNED, NOTHING FAKED", font=font(MONO,28), fill=GOLD+(255,), anchor="ma")
grain(flow.convert("RGB"), 8).save(ASSETS/"flow-diagram.png")

# ---------- individual premium badges (Type B filled showcase) ----------
badges = [
 ("badge-fed-founder.png","★","FED FOUNDER","LEGENDARY · 001–100",GOLD,(40,32,12),(16,12,6)),
 ("badge-fed-lifer.png","∞","FED LIFER","LEGENDARY · 600 XP",GOLD,(36,28,10),(14,10,5)),
 ("badge-day-one-fed.png","1","DAY ONE FED","LEGENDARY · 30 DAYS",GOLD,(38,26,14),(15,10,6)),
 ("badge-fed-insider.png","◆","FED INSIDER","EPIC · 6 MONTHS",VIOLET,(34,20,54),(13,8,26)),
 ("badge-fed-builder-pro.png","⚒","BUILDER PRO","EPIC · EARNED",VIOLET,(30,20,50),(12,8,24)),
 ("badge-fed-subscriber.png","●","SUBSCRIBER","RARE · ACTIVE",CYAN,(10,38,50),(6,18,26)),
]
for name,glyph,label,sub,col,ft,fb in badges:
    img = vgrad(640,640, tuple(max(0,c-6) for c in ft), (5,5,9)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for x in range(0,640,64): d.line([(x,0),(x,640)], fill=(28,26,40,255))
    for y in range(0,640,64): d.line([(0,y),(640,y)], fill=(28,26,40,255))
    draw_shield(img, 320, 320, 400, 500, col, ft, fb, glyph, col, label, sub)
    grain(img.convert("RGB"), 8).save(ASSETS/name)

# ---------- rarity strip ----------
strip = vgrad(1600, 420, (15,13,24), (6,6,11)).convert("RGBA")
rar = [("COMMON","60–90%",BONE,"○"),("UNCOMMON","30–60%",GREEN,"△"),("RARE","10–30%",CYAN,"◇"),
       ("EPIC","2–10%",VIOLET,"◆"),("LEGENDARY","under 2% · only 6",GOLD,"★")]
for i,(name,share,col,glyph) in enumerate(rar):
    cx = 175+i*315
    draw_shield(strip, cx, 175, 200, 250, col, (26,24,36), (10,10,16), glyph, col)
    d = ImageDraw.Draw(strip)
    d.text((cx,335), name, font=font(BOLD,30), fill=(245,240,230,255), anchor="ma")
    d.text((cx,375), share+" of eligible", font=font(REG,22), fill=(168,164,180,255), anchor="ma")
grain(strip.convert("RGB"), 8).save(ASSETS/"rarity-tiers.png")
print("art done:", sorted(p.name for p in ASSETS.iterdir()))
