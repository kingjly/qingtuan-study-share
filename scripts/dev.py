"""Explicit dev data location, isolated from real family progress."""
import sys,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import uvicorn
from school.web import create_app
if __name__=="__main__":
    uvicorn.run(create_app(root/'.work'/os.environ.get("STUDY_DEV","dev")),host="127.0.0.1",
      port=int(os.environ.get("STUDY_PORT","8765")),proxy_headers=False,access_log=False)

