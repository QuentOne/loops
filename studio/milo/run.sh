#!/usr/bin/env bash
# Makes the whole clip on a plain Linux machine: voice, 3D, graphics, sound, edit. Safe to run again: finished parts are kept.
# run.sh [all|tools|prep|globe|3d|edit]: split.sh uses the separate steps to share the work between machines.
set -euo pipefail
cd "$(dirname "$0")"; ROOT=$PWD; W=${WORK:-$HOME/studio-work}; mkdir -p "$W/models"; export MODELS=$W/models
say(){ echo "[$(date +%H:%M:%S)] $*"; }
PY=$W/env/bin/python; CORES=$(nproc); SCALE=${SCALE:-67}; SPP=${SPP:-6}; STEP=${1:-all}
on(){ [ "$STEP" = all ] || [ "$STEP" = "$1" ]; }
SUDO=; [ "$(id -u)" = 0 ] || SUDO=sudo
say "machine: $CORES cores, $(free -g | awk '/Mem/{print $2}') GB"
if [ ! -f "$W/ready" ]; then
  $SUDO apt-get update -qq || true
  $SUDO apt-get install -y -qq ffmpeg libxrender1 libxi6 libxxf86vm1 libxfixes3 libxkbcommon0 libgl1 libegl1 libsm6 libice6 libgomp1 libnss3 libatk-bridge2.0-0 libcups2 libgbm1 libasound2t64 bzip2 >/dev/null || $SUDO apt-get install -y -qq ffmpeg libxrender1 libxi6 libxxf86vm1 libxfixes3 libxkbcommon0 libgl1 libegl1 libsm6 libice6 libgomp1 bzip2 >/dev/null
  command -v uv >/dev/null || pip install -q --break-system-packages uv
  [ -x "$PY" ] || uv venv -q --python 3.13 "$W/env"
  uv pip install -q --python "$PY" bpy==5.3.1 numpy==2.6.0 sherpa-onnx==2.0.4 onnx==1.24.0 onnxruntime==1.32.0 scipy soundfile pillow safetensors coremltools==9.0
  touch "$W/ready"
fi
say "tools ready"; [ "$STEP" != tools ] || exit 0
if on edit || [ "$STEP" = draft ]; then
# Remotion would download its own browser; use one that is already on the machine when there is one.
if [ -z "${CHROME_HEADLESS:-}" ]; then
  for d in "${PLAYWRIGHT_BROWSERS_PATH:-/opt/pw-browsers}" /opt/pw-browsers "$HOME/.cache/ms-playwright" "$HOME/.cache/hyperframes" "$HOME/.cache/puppeteer"; do
    [ -d "$d" ] || continue
    CHROME_HEADLESS=$(find -L "$d" -type f \( -name headless_shell -o -name chrome-headless-shell \) -perm -u+x 2>/dev/null | sort | tail -1)
    [ -z "$CHROME_HEADLESS" ] || break
  done
fi
MODE=headless-shell
if [ -z "${CHROME_HEADLESS:-}" ]; then
  CHROME_HEADLESS=$(find -L /opt/pw-browsers -type f -name chrome -perm -u+x 2>/dev/null | sort | tail -1)
  [ -n "$CHROME_HEADLESS" ] || CHROME_HEADLESS=$(command -v google-chrome || command -v chromium || true)
  MODE=chrome-for-testing
fi
[ -n "$CHROME_HEADLESS" ] || { say "no browser found on this machine for the final edit"; exit 1; }
export CHROME_HEADLESS; "$CHROME_HEADLESS" --version; say "browser for the edit: $CHROME_HEADLESS ($MODE)"
fi
if on prep; then
if [ ! -f 3d/timing.json ]; then
  ( cd "$MODELS"
    [ -d phonon-31m-en ] || { curl -fsSL -o ph.zip https://github.com/gradium-ai/xn-ptts/releases/download/v0.10.2/phonon-31m-en-coreml.zip; python3 -I -m zipfile -e ph.zip .; }
    [ -d sherpa-onnx-zipformer-small-en-2023-06-26 ] || curl -fsSL https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-zipformer-small-en-2023-06-26.tar.bz2 | tar xj )
  [ -f "$MODELS/phonon-31m-en/mimi-step.onnx" ] || "$PY" voice/phonon.py convert "$MODELS/phonon-31m-en"
  "$PY" voice/say.py
fi
say "voice ready"
( cd hf; [ -d node_modules ] || npm ci --no-audit --no-fund --loglevel=error )
"$PY" assets.py; rm -rf 3d/faces; ( cd 3d; "$PY" face.py; "$PY" sound.py ); ( cd hf; "$PY" build.py >/dev/null )
say "faces, sound and graphics ready"
( cd 3d; for p in day night; do [ -f plate_$p.png ] || "$PY" film.py --cpu --plate $p >plate.log 2>&1 || { tail -15 plate.log; exit 1; }; done ); say "backgrounds ready"
fi
if on 3d; then
( cd 3d; "$PY" film.py --cpu --scale "$SCALE" --spp "$SPP" --off "${OFF:-0}" --mod "${MOD:-1}" 2>&1 | grep --line-buffered -E "FRAME|rror" | awk 'NR%5==1{print;fflush()}' ); say "3D ready: $(ls 3d/frames/0*.png | wc -l) frames"
fi
if on globe; then
( cd hf; export HYPERFRAMES_SKIP_SKILLS=1; mkdir -p out; for s in p/*/; do s=$(basename "$s"); [ -d out/$s ] || npx hyperframes render p/$s --format png-sequence -o out/$s -w 2 --no-browser-gpu >out/$s.log 2>&1 || { tail -20 out/$s.log; exit 1; }; done ); say "graphics ready"
fi
if on edit; then
( cd rm; [ -d node_modules ] || npm ci --no-audit --no-fund --loglevel=error ); "$PY" prep.py
"$PY" - <<'PY'
import json,os,sys
sys.path.insert(0,'3d');E=json.load(open('hf/edit.json'));cu=sorted((v,k) for k,v in E['cuts'].items())
shot=lambda f:max((c for c in cu if c[0]<=(f-1)/E['fps']+1e-3),default=cu[0])[1]
miss=[f for f in range(1,E['N']+1) if shot(f)!='r' and not os.path.exists(f'rm/public/f3/{f:04d}.jpg')]
if miss:sys.exit(f'3D frames missing: {miss}')
PY
( cd rm; npx remotion render src/index.tsx Film out.mp4 --chrome-mode="$MODE" --crf=16 --color-space=bt709 2>&1 | tail -3 )
mkdir -p ../out; cp rm/out.mp4 ../out/honest-man.mp4
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration -of compact ../out/honest-man.mp4
ffmpeg -hide_banner -i ../out/honest-man.mp4 -af ebur128=peak=true -vf blackdetect=d=0.1 -f null - 2>&1 | grep -E "^ +(I|Peak):|black_start" || true
ffmpeg -v error -y -i ../out/honest-man.mp4 -vf "fps=1,scale=216:-1,tile=10x6" -frames:v 1 ../out/honest-man-sheet.jpg; say DONE
fi
# ---- draft: two small stills per shot, then the whole edit with them, to judge framing, captions and sound before the full render ----
if [ "$STEP" = draft ]; then
  T=$("$PY" -c "
import sys;sys.path.insert(0,'3d')
from acting import *
B=[b for _,b in SHOTS]+[DUR]
print(','.join(f'{B[i]+(B[i+1]-B[i])*q:.3f}' for i,(k,_) in enumerate(SHOTS) if k not in FLAT for q in (.3,.85)))")
  ( cd 3d; "$PY" film.py --cpu --scale 40 --spp 4 --still "${STILLS:-$T}" --out st 2>&1 | grep --line-buffered -E "FRAME|rror|File|line" | tail -40 ); say "stills ready"
  ( cd rm; [ -d node_modules ] || npm ci --no-audit --no-fund --loglevel=error ); "$PY" prep.py --fill
  ( cd rm; npx remotion render src/index.tsx Film out.mp4 --chrome-mode="$MODE" --scale=.4 --crf=22 2>&1 | tail -3 )
  mkdir -p ../out; cp rm/out.mp4 ../out/draft.mp4; "$PY" - <<'PY'
import glob,subprocess,os
from PIL import Image
F=sorted(int(os.path.basename(x)[:4]) for x in glob.glob('3d/st/[0-9]*.png'));os.makedirs('s',exist_ok=True)
subprocess.run(['ffmpeg','-v','error','-y','-i','rm/out.mp4','-vf',"select='"+'+'.join(f'eq(n,{f-1})' for f in F)+"',scale=324:-1",'-fps_mode','passthrough','s/%03d.jpg'],check=True)
I=[Image.open(x) for x in sorted(glob.glob('s/*.jpg'))];w,h=I[0].size
for p in range(0,len(I),18):
    q=I[p:p+18];S=Image.new('RGB',(w*6,h*((len(q)+5)//6)));[S.paste(im,(i%6*w,i//6*h)) for i,im in enumerate(q)];S.save(f'../out/draft-{p//18+1}.jpg',quality=86)
PY
  say DONE
fi
