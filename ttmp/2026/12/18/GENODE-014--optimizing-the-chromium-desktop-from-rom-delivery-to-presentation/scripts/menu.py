"""Time the appearance of the 1920x1080 Sculpt menu on a fresh lab boot."""
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from PIL import Image

ticket = Path(__file__).resolve().parents[1]
scripts = next(ticket.parents[1].glob("17/GENODE-010--*/scripts"))
sys.path.insert(0,str(scripts/'10-serial'))
spec = importlib.util.spec_from_file_location('recorder',scripts/'10-serial/profile.py')
rec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)
name, image, ram = sys.argv[1:]
directory = ticket/'sources'
shot = directory/'local'/(name+'.ppm')
sock = Path('..')/(name+'.qmp')
# Coordinates of Files and Components in the saved 1920x1080 desktop.
region = (874,10,1046,29)
with Image.open(directory/'screenshots/menu-reference.png') as ref:
    menu = ref.crop(region).convert("RGB").tobytes()
marks = {}
go = threading.Event()
def elapsed():
    return round(time.monotonic()-start,6)

def serial():
    with (directory/'local'/(name+'.serial')).open('wb') as log:
        for line in guest.stdout:
            now = elapsed()
            log.write(line)
            for key, token in [('kernel',b'Boot config: debug_port'),('user',b'dropped to user space'),
                               ('init',b'assigned to init'),('fb',b'using boot framebuffer:'),
                               ('retype_start',b'PERF span=retype phase=begin bits=12'),
                               ('retype_end',b'PERF span=retype phase=end bits=12'),
                               ('folio',b'blink Blink first frame'),('browser',b'web_browser content frame')]:
                if token in line:
                    marks.setdefault(key, now)
            if 'fb' in marks:
                go.set()
    go.set()

if sock.exists() or (directory/'screenshots'/(name+'.png')).exists():
    raise ValueError('choose a fresh capture name')
start=time.monotonic()
with subprocess.Popen(['bash',scripts/'03-boot.sh',image,name,'','2',ram,'memfd',sock,'none'],
                      stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as guest:
    reader = threading.Thread(target=serial)
    reader.start()
    timer=threading.Timer(300,guest.terminate)
    timer.start()
    try:
        go.wait()
        with socket.socket(socket.AF_UNIX) as conn:
            conn.connect(str(sock))
            stream=conn.makefile('rwb',buffering=0)
            assert 'QMP' in json.loads(stream.readline())
            rec.qmp(stream,'qmp_capabilities')
            # 0.2 s sampling target resolves tenths of seconds. Report observed bounds.
            previous=marks['fb']
            while guest.poll() is None:
                before=elapsed()
                rec.qmp(stream,'screendump',filename=str(shot))
                after=elapsed()
                with Image.open(shot) as im:
                    if im.crop(region).convert('RGB').tobytes()==menu:
                        marks['last_negative_start']=previous
                        marks['menu_by']=after
                        im.save(directory/'screenshots'/(name+'.png'))
                        break
                if 'folio' in marks and 'browser' in marks:
                    break
                previous=before
                time.sleep(.2)
    finally:
        timer.cancel()
        guest.terminate()
        reader.join()
print(json.dumps(dict(name=name,image=image,ram_mib=int(ram),**marks)))
if 'menu_by' not in marks:
    raise SystemExit("menu not matched")
