"""Install the two model files in a private local cache and pin their hashes."""
from pathlib import Path
import hashlib,requests,os
CACHE=Path(os.environ.get('FRC_CACHE',Path(__file__).resolve().parents[1]/'.cache')).resolve()
MODELS={
 'reader.pt':('jonathannorris/frc-vision-scout/resolve/main/small_bumper_reader.pt','90999ea54a1a89014e2b389141b49913685d3108fa62399334f12dac66c333aa'),
 'detector.pt':('TeamParadox/parallax-det-v5/resolve/main/det_v5_main_yolo26l.pt','be5f2624a0b4ab5c28df8b74dbd1d4fe0b01e6c0c18ed12fc2af069166a69c2d')}
def setup():
 CACHE.mkdir(exist_ok=True,parents=True)
 for name,(url,digest) in MODELS.items():
  p=CACHE/name
  if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==digest:continue
  print('Installing',name,flush=True)
  d=requests.get('https://huggingface.co/'+url,timeout=120)
  d.raise_for_status()
  if hashlib.sha256(d.content).hexdigest()!=digest:raise ValueError('Weight checksum mismatch. Check the upstream model release.')
  p.write_bytes(d.content)
if __name__=='__main__':setup()
