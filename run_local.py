"""Run the built frontend and FastAPI with a project-local MongoDB on Windows."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".local"
URI = "mongodb://127.0.0.1:27137"


def main():
    if not (ROOT / "frontend/dist/index.html").is_file():
        sys.exit("Build frontend first with npm run build.")
    installed = sorted(Path(os.environ.get("ProgramFiles", "C:/Program Files")).glob("MongoDB/Server/*/bin/mongod.exe"))
    binary = shutil.which("mongod") or (installed[-1] if installed else None)
    if not binary:
        sys.exit("MongoDB Community Server is required for local mode.")
    data = STATE / "mongo"
    data.mkdir(parents=True, exist_ok=True)
    mongo = None
    with MongoClient(URI,serverSelectionTimeoutMS=500) as client:
        try:
            options=client.admin.command("getCmdLineOpts")
            existing=options.get("parsed",{}).get("storage",{}).get("dbPath","")
            if not existing or Path(existing).resolve()!=data.resolve():
                sys.exit("Port 27137 is occupied by a different database.")
        except ConnectionFailure:
            mongo = subprocess.Popen([str(binary), "--bind_ip", "127.0.0.1", "--port", "27137",
                                      "--dbpath", str(data), "--logpath", str(STATE / "mongo.log"), "--logappend"])
    try:
        with MongoClient(URI, serverSelectionTimeoutMS=500) as client:
            for _ in range(30):
                if mongo and mongo.poll() is not None:
                    sys.exit("Local MongoDB could not start. Check .local/mongo.log and port 27137.")
                try:
                    client.admin.command("ping")
                    break
                except ConnectionFailure:
                    time.sleep(0.25)
            else:
                sys.exit("Local MongoDB did not become ready.")
        print("Pathwise is opening at http://127.0.0.1:8000", flush=True)
        import uvicorn
        os.environ["MONGODB_URI"] = URI
        sys.path.insert(0, str(ROOT / "backend"))
        uvicorn.run("main:app", host="127.0.0.1", port=8000, access_log=False)
    finally:
        if mongo and mongo.poll() is None:
            try:
                with MongoClient(URI, serverSelectionTimeoutMS=1000) as client:
                    client.admin.command("shutdown", timeoutSecs=3)
            except ConnectionFailure:
                pass
            mongo.wait(timeout=30)


if __name__ == "__main__":
    main()
