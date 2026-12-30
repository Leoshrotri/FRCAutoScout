"""Deploy with modal deploy cloud.py after limiting the workspace budget."""
from pathlib import Path
import modal
app=modal.App("frcautoscout")
root=Path(__file__).parent
image=(modal.Image.debian_slim(python_version="3.11")
 .apt_install("ffmpeg","libgl1","libglib2.0-0")
 .pip_install("torch","torchvision","ultralytics","opencv-python","scipy","requests","yt-dlp[default]","deno")
 .env({"FRC_CLOUD":"1","FRC_CACHE":"/tmp/frc","YOLO_CONFIG_DIR":"/tmp/frc/config"})
 .add_local_dir(root/"auto","/app/auto",ignore=["__pycache__","*.pyc"],copy=True)
 .run_commands("python /app/auto/prepare.py"))
@app.function(image=image,gpu="T4",cpu=2,memory=8192,max_containers=1,scaledown_window=120,timeout=1200)
@modal.concurrent(max_inputs=16)
@modal.web_server(8765,startup_timeout=120)
def web():
 import subprocess
 subprocess.Popen(["python","/app/auto/server.py"])
