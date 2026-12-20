"""Display-referred metrics on exported, tone-mapped 8-bit RGB frames."""
from pathlib import Path
import csv
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/"results"
def read(name):
    return np.asarray(Image.open(root/(name+".png")).convert('RGB'),dtype=float)/255
def compare(a,b):
    diff=read(a)-read(b)
    mse=np.mean(diff**2)
    return [a,b,mse,-10*np.log10(mse) if mse else 'inf',abs(diff).max(),np.mean(np.any(diff!=0,axis=-1))]
rows=[compare(m+str(n),'ref512') for m in ['mis','bsdf'] for n in [1,4,16,64]]
rows.extend(compare(m,m+'_reverse') for m in ['oit','alpha'])
rows.extend(compare(m,'ppll') for m in ['oit','alpha','ppll_reverse'])
rows.append(compare('tree','linear'))
with (root/'metrics.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['image','reference','MSE','PSNR_dB','max_abs','changed_pixels_ratio'])
    writer.writerows(rows)
if rows[-1][2]>1e-5 or rows[8][2]>=rows[9][2] or rows[12][2]>1e-5:
    raise SystemExit("Traversal or blending regression")
