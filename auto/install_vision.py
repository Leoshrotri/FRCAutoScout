"""Optional Apple Silicon installation. Keep the vision stack isolated from detection."""
from pathlib import Path
import platform
import sys
import subprocess
import hashlib
import requests
from prepare import CACHE

REPO='mlx-community/Qwen3-VL-4B-Instruct-4bit'
REV='2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b'
SHA='90eeb02604181dbcccd0a30a1f550a4a8928ca7dcbee4aee1449239306cfdfca'
FILES='added_tokens.json chat_template.jinja chat_template.json config.json generation_config.json merges.txt model.safetensors.index.json preprocessor_config.json special_tokens_map.json tokenizer.json tokenizer_config.json video_preprocessor_config.json vocab.json model.safetensors'

def install():
    if platform.system()!='Darwin' or platform.machine()!='arm64':
        raise SystemExit('Local MLX review requires Apple Silicon.')
    folder=CACHE/'qwen'
    folder.mkdir(parents=True,exist_ok=True)
    env=CACHE/'vision'
    if not (env/'bin/python').exists():
        subprocess.run([sys.executable,'-m','venv',str(env)],check=True)
    subprocess.run([str(env/'bin/python'),'-m','pip','install','mlx-vlm==0.8.6'],check=True)
    for name in FILES.split():
        dest=folder/name
        if dest.exists():
            if name!='model.safetensors':continue
            with dest.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()==SHA:continue
        temp=folder/(name+'.part')
        digest=hashlib.sha256()
        with requests.get(f'https://huggingface.co/{REPO}/resolve/{REV}/{name}',stream=True,timeout=120) as r:
            r.raise_for_status()
            with temp.open('wb') as f:
                for block in r.iter_content(1024*1024):
                    f.write(block)
                    digest.update(block)
        if name=='model.safetensors' and digest.hexdigest()!=SHA:
            raise ValueError('Model checksum mismatch')
        temp.replace(dest)

if __name__=='__main__':
    install()
