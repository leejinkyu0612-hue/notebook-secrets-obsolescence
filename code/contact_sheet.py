import sys, fitz
from PIL import Image
pdf, out = sys.argv[1:3]
d = fitz.open(pdf)
for i, p in enumerate(d):
    if p.get_images():
        print("page", i + 1, "images", len(p.get_images()))
ims = []
for p in d:
    px = p.get_pixmap(dpi=45)
    ims.append(Image.frombytes("RGB", (px.width, px.height), px.samples))
w, h = ims[0].size; cols = 6; rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows), "white")
for k, im in enumerate(ims):
    sheet.paste(im, ((k % cols) * w, (k // cols) * h))
sheet.save(out)
print("pages", len(ims))
