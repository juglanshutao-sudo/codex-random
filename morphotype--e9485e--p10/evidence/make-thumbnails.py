"""Regenerate local thumbnails from exactly the field and palette in the studio."""
from PIL import Image
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
for i in range(3):
    s="const {Field,pixels}=require('./field.js'); process.stdout.write(Buffer.from(pixels(new Field(%d).start(),3)))"%i
    img=Image.frombytes("RGBA",(672,432),subprocess.check_output(["node","-e",s],cwd=root))
    img.convert("RGB").resize((336,216),Image.Resampling.LANCZOS).save(root/'plates'/f'{i}.png')
