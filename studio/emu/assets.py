"""Gathers what the HyperFrames scenes need: font, libraries, map, sticker cut-outs. Run after `npm i` in hf/ and `film.py --cut` in 3d/."""
import os,glob,json,shutil
from PIL import Image,ImageFilter
H=os.path.dirname(os.path.abspath(__file__));A=H+'/hf/common/assets/';N=H+'/hf/node_modules/'
for s in('d3-array/dist/d3-array.min.js','d3-geo/dist/d3-geo.min.js','topojson-client/dist/topojson-client.min.js','gsap/dist/gsap.min.js'):shutil.copy(N+s,A)
open(A+'world.js','w').write('window.WORLD='+open(N+'world-atlas/countries-50m.json').read())
shutil.copy(H+'/3d/Lilita.ttf',A);shutil.copy(H+'/3d/Lilita.ttf',H+'/rm/public/')
for p in glob.glob(H+'/3d/cut/*.png'):
    im=Image.open(p).convert('RGBA');a=im.split()[3].point(lambda v:255 if v>90 else 0);o=a.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1.2));w=Image.new('RGBA',im.size,(255,)*4);w.putalpha(o);w.alpha_composite(im);w.save(A+os.path.basename(p))
