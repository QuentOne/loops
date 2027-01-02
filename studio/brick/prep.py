"""3D frames -> sharpened 1080x1920 jpg; HyperFrames frames -> public/. --fill: stand-ins for frames not rendered yet"""
import os,glob,sys,json,shutil
from multiprocessing import Pool
from PIL import Image,ImageFilter
os.chdir(os.path.dirname(os.path.abspath(__file__)));P=os.path.abspath('rm/public')
def one(a):
    s,d=a;im=Image.open(s).convert('RGB')
    if 'f3/' in d:im=im.resize((1080,1920),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,70,2))
    im.save(d,quality=94,subsampling=0)
if __name__=='__main__':
    os.makedirs(P+'/f3',exist_ok=True);J=[]
    FL=P+'/../fills.txt'
    if os.path.exists(FL):
        for d in open(FL).read().split():
            if os.path.exists(d) and os.stat(d).st_nlink>1:os.remove(d)
        os.remove(FL)
    for s in sorted(glob.glob('3d/frames/[01]*.png')):
        d=f"{P}/f3/{os.path.basename(s)[:-4]}.jpg"
        if not os.path.exists(d) or os.path.getmtime(d)<os.path.getmtime(s) or os.path.islink(d):
            if os.path.islink(d):os.remove(d)
            J.append((s,d))
    for m in[os.path.basename(x) for x in glob.glob('hf/out/*') if os.path.isdir(x) and not x.endswith('hud')]:
        os.makedirs(f'{P}/hf/{m}',exist_ok=True)
        for k,s in enumerate(sorted(glob.glob(f'hf/out/{m}/*.png'))):
            d=f'{P}/hf/{m}/{k+1:04d}.jpg'
            if not os.path.exists(d) or os.path.getmtime(d)<os.path.getmtime(s):J.append((s,d))
    os.makedirs(P+'/hf/hud',exist_ok=True)
    for k,s in enumerate(sorted(glob.glob('hf/out/hud/*.png'))):shutil.copy(s,f'{P}/hf/hud/{k+1:04d}.png')
    with Pool(os.cpu_count()) as p:p.map(one,J,8)
    if '--fill' in sys.argv:
        F=open(FL,'w')
        H={int(os.path.basename(x)[:4]):x for x in glob.glob('3d/st/*.png')};E=json.load(open('hf/edit.json'));cu=sorted((v,k) for k,v in E['cuts'].items())
        for i in range(1,E['N']+1):
            d=f'{P}/f3/{i:04d}.jpg'
            if not os.path.exists(d):
                sh=lambda i:max((v,k) for v,k in cu if v<=(i-1)/30+1e-6)[1];c=[j for j in H if sh(j)==sh(i)]
                if c:
                    j=min(c,key=lambda j:abs(j-i));t=f'{P}/fill_{j}.jpg'
                    if not os.path.exists(t):one((H[j],t+''));Image.open(t).resize((1080,1920)).save(t)
                    os.symlink(t,d+'x');os.link(t,d);os.remove(d+'x');F.write(d+'\n')
    print(len(J),'converted')
