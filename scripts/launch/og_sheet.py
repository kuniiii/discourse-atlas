"""Composes og_sheet.mjs's pairs (share image | live canvas) into one sheet, two pairs per row."""
import json, sys
from PIL import Image, ImageDraw, ImageFont

rows = json.load(open(sys.argv[1]))
OW, OH, LW, PAD, LAB = 520, 273, 460, 16, 22
pairw = OW + LW + PAD
W = 2 * pairw + 3 * PAD
n = (len(rows) + 1) // 2
H = n * (OH + LAB + PAD) + PAD
sheet = Image.new("RGB", (W, H), "#F6F3EA")
dr = ImageDraw.Draw(sheet)
for k, r in enumerate(rows):
    x = PAD + (k % 2) * (pairw + PAD)
    y = PAD + (k // 2) * (OH + LAB + PAD)
    dr.text((x, y), f"{r['key']}  {r['name']}   (left: share image, right: the live map's canvas)", fill="#1E1E2E")
    og = Image.open(r["og"]).convert("RGB").resize((OW, OH), Image.LANCZOS)
    lv = Image.open(r["live"]).convert("RGB")
    lv = lv.resize((LW, round(lv.height * LW / lv.width)), Image.LANCZOS)
    sheet.paste(og, (x, y + LAB))
    sheet.paste(lv.crop((0, 0, LW, min(lv.height, OH))), (x + OW + PAD, y + LAB))
sheet.save(sys.argv[2])
print(sys.argv[2], sheet.size)
