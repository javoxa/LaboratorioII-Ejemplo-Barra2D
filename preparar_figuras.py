"""Copiar las figuras reproducidas al directorio de composición del paper."""
from pathlib import Path
base = Path(__file__).resolve().parent
from PIL import Image, ImageOps
for photo in (base / 'capturas_fotos').iterdir():
    if photo.suffix.lower() not in ('.jpg', '.png'):
        continue
    image = ImageOps.exif_transpose(Image.open(photo)).convert('RGB')
    image.thumbnail((2200, 2200))
    image.save(base / 'informe/figuras' / photo.name, quality=90)
