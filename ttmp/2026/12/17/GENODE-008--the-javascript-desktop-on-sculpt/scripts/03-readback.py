"""Read a closed Folio overlay and compare the committed bytes with the replay."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess as sp
from tempfile import TemporaryDirectory

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("disk", type=Path)
args = cli.parse_args()
# Same closed-overlay extraction as GENODE-007/05-readback.py. That check
# expects its own exact fixture. Here the JS host generates a fresh writer ID.
sp.run(["qemu-img","check",args.disk],check=True)
with TemporaryDirectory(dir="build") as temp:
    raw, volume = Path(temp)/"disk", Path(temp)/"part3"
    sp.run(["qemu-img","convert","-f","qcow2","-O","raw",args.disk,raw],check=True)
    part = sp.check_output(["sgdisk","-i","3",raw],text=True)
    start = int(re.search(r"First sector: (\d+)",part)[1])
    sectors = int(re.search(r"Partition size: (\d+)",part)[1])
    sp.run(["dd",f"if={raw}",f"of={volume}","bs=1M","iflag=skip_bytes,count_bytes",
            f"skip={512*start}",f"count={512*sectors}","status=none","conv=sparse"],check=True)
    path = "/recall/js_store/recall/collection.json"
    data = sp.check_output(["debugfs","-R","cat "+path,volume])
    record = json.loads(data)
    assert record["items"] == [
        {
            "url": "https://genode.org/documentation",
            "title": "Genode documentation",
            "note": "Check keyboard focus and GUI routing."
        },
        {
            "url": "https://sel4.systems/",
            "title": "The seL4 microkernel",
            "note": "Read the kernel reference before the next boot."
        },
        {
            "url": "https://v8.dev/docs/embed",
            "title": "Embedding V8",
            "note": "Trace the call from JavaScript to the native host. Compare it with the console."
        }
    ]
    assert record["revision"] == 5 and record["ack"]["seq"] == 5
    assert isinstance(record["ack"]["generation"], str) and record["ack"]["generation"]
    print("verified",path,len(data),"bytes",sha256(data).hexdigest())
    print("revision",record["revision"],"ack sequence",record["ack"]["seq"])
    print(json.dumps(record["items"],ensure_ascii=False,indent=2))
