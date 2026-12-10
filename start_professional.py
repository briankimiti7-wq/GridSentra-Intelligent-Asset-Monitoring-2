"""Launch this exact checkout on a fresh loopback port; verify session identity."""
import os, sys, subprocess, time, urllib.request, webbrowser, socket, secrets, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RELEASE='GS-UNIFIED-2026-12-10-R2'

def main():
    os.chdir(ROOT)
    from gridsentra.config import Config
    cfg=Config.load()
    if cfg.mode!='laptop': raise SystemExit('Professional UI supports laptop mode only; authenticated site mode is not migrated.')
    token=secrets.token_hex(24)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
    env=dict(os.environ, GRIDSENTRA_SESSION_TOKEN=token, GRIDSENTRA_WEB_PORT=str(port), GRIDSENTRA_RELEASE=RELEASE)
    url=f'http://127.0.0.1:{port}'
    print(f'Release: {RELEASE}\nProject: {ROOT}\nData: {cfg.data}\nURL: {url}',flush=True)
    children=[]
    try:
        children.append(subprocess.Popen([sys.executable,'-m','uvicorn','professional_api:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env))
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(120):
            if children[0].poll() is not None: raise RuntimeError('Server failed; no older instance will be opened.')
            try:
                with opener.open(url+'/api/launch-identity',timeout=1) as response: identity=json.load(response)
                if identity=={'release':RELEASE,'session':token,'root':str(ROOT)}: break
            except (OSError,ValueError): pass
            time.sleep(.5)
        else: raise RuntimeError('Current project identity could not be verified.')
        children.append(subprocess.Popen([sys.executable,'worker.py'],cwd=ROOT,env=env))
        print('Verified current project. Keep this terminal open.',flush=True)
        if os.getenv('GRIDSENTRA_OPEN_BROWSER','1')=='1': webbrowser.open(url+'/?release='+RELEASE+'&session='+token[:12])
        return children[0].wait()
    finally:
        for p in children:
            if p.poll() is None: p.terminate()
        for p in children:
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
if __name__=='__main__':sys.exit(main())
