import glob,sys
from PIL import Image
F=sorted(glob.glob(sys.argv[1]+'/0*.png')+glob.glob(sys.argv[1]+'/1*.png'));c=int(sys.argv[3]) if len(sys.argv)>3 else 6;w=1920//c;h=w*16//9;s=Image.new('RGB',(c*w,-(-len(F)//c)*h))
for k,p in enumerate(F):s.paste(Image.open(p).convert('RGB').resize((w-4,h-4)),(k%c*w,k//c*h))
s.save(sys.argv[2],quality=90)
