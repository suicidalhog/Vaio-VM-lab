#!/usr/bin/env python3
"""CI-only bridge from QEMU's restricted host forwarding to guest loopback.
Never run on an installed system or a guest with any other writable disk.
"""
import json,os,select,socket,socketserver,subprocess,sys,time
from pathlib import Path
def guard():
    assert Path("/sys/class/dmi/id/product_name").read_text().strip()=="VAIO-INSTALL-CI"
    assert subprocess.check_output(["systemd-detect-virt"],text=True).strip() in {"qemu","kvm"}
    assert subprocess.check_output(["findmnt","-n","-o","FSTYPE","/"],text=True).strip()=="overlay"
    assert subprocess.check_output(["rpm","-q","--qf","%{VERSION}","anaconda-webui"],text=True)=="90"
    data=json.loads(subprocess.check_output(["lsblk","-b","-J","-o","NAME,TYPE,SIZE,RO"],text=True))
    disks=[x for x in data["blockdevices"] if x["type"]=="disk" and not (x["name"].startswith("zram") and Path("/sys/class/block",x["name"],"comp_algorithm").is_file())]
    assert len(disks)==1 and disks[0]["name"]=="vda" and int(disks[0]["size"])==64*1024**3 and not disks[0]["ro"] and not disks[0].get("children")
class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        # QEMU slirp forwards connections from its gateway only.
        if self.client_address[0]!="10.0.2.2":return
        with socket.create_connection(("127.0.0.1",80),timeout=10) as remote:
            self.request.settimeout(60);remote.settimeout(60)
            pair=[self.request,remote]
            while True:
                ready,_,_=select.select(pair,[],[],120)
                if not ready:return
                for src in ready:
                    data=src.recv(65536)
                    if not data:return
                    (remote if src is self.request else self.request).sendall(data)
class Server(socketserver.ThreadingTCPServer):
    daemon_threads=True
    allow_reuse_address=True
if __name__=="__main__":
    guard()
    assert Path("/run/anaconda/backend_ready").is_file()
    with socket.create_connection(("127.0.0.1",80),timeout=10):pass
    with Server(("10.0.2.15",18080),Handler) as server:
        print("VAIO_RESTRICTED_WEBUI_PROXY_READY",flush=True)
        server.serve_forever()
