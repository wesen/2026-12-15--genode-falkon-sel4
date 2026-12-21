#!/usr/bin/env python3
"""A silent synthetic VP8 clip, range-serving localhost and numeric playback evidence."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import re,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'sources/local'
clip=root/'test.webm'
# 24 fps film cadence, ten seconds to distinguish startup, steady playback and EOS.
if not clip.exists():
    subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=size=640x360:rate=24',
        '-frames:v','240','-an','-c:v','libvpx','-threads','2','-f','webm',clip],check=True)
subprocess.run(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,width,height,nb_read_frames','-of','compact',clip],check=True)
page=b"""<!doctype html><title>Playback check</title>
<style>body{background:#172425;color:#fff;font:18px sans-serif;margin:36px}video{display:block}p{font:18px monospace}</style>
<p>SCULPT / 640 x 360 / 24 FPS / VP8 / SILENT</p>
<video width=640 height=360 controls muted playsinline></video><p id=state>Starting</p>
<script>
const video=document.querySelector('video')
const started=performance.now()
function event(what){
 const quality=video.getVideoPlaybackQuality()
 const t=Math.round(video.currentTime*1000)
 const message=[what,t,quality.totalVideoFrames,quality.droppedVideoFrames,Math.round(performance.now()-started),video.error?.code||0]
 document.querySelector('#state').textContent=what+' / '+t+' ms / '+quality.totalVideoFrames+' frames / '+quality.droppedVideoFrames+' dropped'
 fetch('/stats/'+message.join('/')).catch(()=>{})
}
for(const name of ['playing','waiting','ended','error'])video.addEventListener(name,()=>event(name))
video.src='/test.webm'
video.muted=true
video.play().catch(()=>event('rejected'))
const timer=setInterval(()=>{if(video.ended||video.error)clearInterval(timer);else event('sample')},2000)
</script>"""

class Probe(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if self.path=='/':
            self.send_response(200)
            self.send_header('Content-Type','text/html')
            body=page
        elif self.path=='/test.webm':
            body=clip.read_bytes()
            span=re.fullmatch('bytes=([0-9]+)-([0-9]*)',self.headers.get('Range',''))
            if span:
                start=int(span[1])
                end=int(span[2]) if span[2] else len(body)-1
                if not 0<=start<=end<len(body):return self.send_error(416)
                self.send_response(206)
                self.send_header('Content-Range',f'bytes {start}-{end}/{len(body)}')
                body=body[start:end+1]
            else:self.send_response(200)
            self.send_header('Accept-Ranges','bytes')
            self.send_header('Content-Type','video/webm')
        elif re.fullmatch('/stats/(playing|waiting|ended|error|rejected|sample)(/[0-9]+){5}',self.path):
            print(self.path,flush=True)
            self.send_response(204)
            body=b''
        else:return self.send_error(404)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

server=ThreadingHTTPServer(('127.0.0.1',0),Probe)
print('port',server.server_port,flush=True)
server.serve_forever()
