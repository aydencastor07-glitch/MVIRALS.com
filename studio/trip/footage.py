"""Turn a still of the phone-footage shot into the picture on Emma's phone. usage: footage.py STILL"""
import sys, os; from PIL import Image, ImageDraw, ImageFont, ImageEnhance
H = os.path.dirname(os.path.abspath(__file__)); im = Image.open(sys.argv[1]).convert('RGB'); w, h = im.size; nw = int(h * 70 / 150); im = im.crop(((w - nw) // 2, 0, (w + nw) // 2, h)).resize((700, 1500), Image.LANCZOS); im = ImageEnhance.Color(im).enhance(1.1)
d = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 44); d.rounded_rectangle((245, 60, 455, 122), 18, fill=(215, 25, 25)); d.text((350, 91), '00:07', font=f, fill='white', anchor='mm')
d.ellipse((285, 1330, 415, 1460), outline='white', width=8); d.rounded_rectangle((325, 1370, 375, 1420), 9, fill=(230, 30, 30)); im.save(f'{H}/../build/footage.jpg', quality=94)
