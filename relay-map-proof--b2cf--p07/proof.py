"""Inspect relay assignments, render print packets, or replay a saved certificate."""
import argparse
import base64
import json
import sys
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import NamedTemporaryFile
from courseproof import LIMIT, audit
from report import HERE, h, report

def selection(text):
    return [s.strip() for s in text.split(",") if s.strip()]

def input_bytes(path):
    with Path(path).open("rb") as f:
        raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("文件超过 8 MiB")
    return raw

def save(path,raw):
    path=Path(path)
    with NamedTemporaryFile(dir=path.parent,delete=False) as f:
        temp=Path(f.name)
        try:
            f.write(raw)
            f.flush()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)

def verify(raw,stored):
    if not isinstance(stored,dict) or stored.get("format")!="relay-proof/1":
        raise ValueError("无法识别证书格式")
    sel=stored.get("selection")
    ref=stored.get("reference")
    if not isinstance(sel,list) or not all(isinstance(k,str) for k in sel) or not (ref is None or isinstance(ref,str)):
        raise ValueError("证书可比组或基准字段错误")
    rebuilt=audit(raw,sel,ref)
    if json.dumps(stored,sort_keys=True)!=json.dumps(rebuilt,sort_keys=True):
        raise ValueError("复算不符：输入摘要、分派或结论已改变")
    return rebuilt

class LocalDesk(BaseHTTPRequestHandler):
    def page(self,code,html):
        data=html.encode()
        self.send_response(code)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path!="/":
            self.send_error(404)
            return
        data=input_bytes(HERE/"samples/pine-relay.xml")
        self.page(200,report(audit(data),data))
    def do_POST(self):
        if self.path!="/audit":
            self.send_error(404)
            return
        parts={}
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=(3*LIMIT):
                raise ValueError("文件过大或为空")
            mimetype=self.headers.get("Content-Type","")
            if not mimetype.startswith("multipart/form-data;"):
                raise ValueError("需要文件表单")
            payload=b"Content-Type: "+mimetype.encode()+b"\r\n\r\n"+self.rfile.read(length)
            parts={p.get_param("name",header="content-disposition"):p.get_payload(decode=True) for p in BytesParser(policy=default).parsebytes(payload).iter_parts()}
            data=parts.get("xml") or base64.b64decode(parts.get("source",b""),validate=True)
            settings=selection(parts.get("selected",b"").decode())
            reference=parts.get("reference",b"").decode().strip() or None
            self.page(200,report(audit(data,settings,reference),data))
        except (ValueError,UnicodeError) as e:
            # Recover the previous source even when the replacement XML is invalid.
            try:
                previous=base64.b64decode(parts.get("source",b""),validate=True)
                last_selection=selection(parts.get("prior_selected",b"").decode())
                last_reference=parts.get("prior_reference",b"").decode() or None
                old=audit(previous,last_selection,last_reference)
            except (ValueError,UnicodeError):
                previous=input_bytes(HERE/"samples/pine-relay.xml")
                old=audit(previous)
            notice='<div class="error" role="alert"><b>未生成校样单</b><p>'+h(e)+'</p><button onclick="document.querySelector(&quot;details&quot;).open=true;document.querySelector(&quot;summary&quot;).focus()">返回并修正</button></div>'
            self.page(400,report(old,previous).replace("<main>","<main>"+notice,1))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    desk=sub.add_parser("serve",help="打开本机离线工作台")
    desk.add_argument("--port",type=int,default=8707)
    for cmd in ["audit","list","verify"]:
        s=sub.add_parser(cmd)
        s.add_argument("xml",type=Path)
        if cmd=="audit":
            s.add_argument("--teams",default="",help="逗号分隔的分派键，如 R1T1,R1T2")
            s.add_argument("--base",help="基准分派键")
            s.add_argument("--html",type=Path)
            s.add_argument("--json",type=Path)
        elif cmd=="verify":
            s.add_argument("certificate",type=Path)
    a=p.parse_args()
    if a.cmd=="serve":
        with ThreadingHTTPServer(("127.0.0.1",a.port),LocalDesk) as server:
            print(f"本机工作台 http://127.0.0.1:{server.server_port}/",flush=True)
            server.serve_forever()
        return
    data=input_bytes(a.xml)
    if a.cmd=="verify":
        verify(data,json.loads(a.certificate.read_bytes()))
        print("证书与原始 XML 逐字段复算一致")
        return
    d=audit(data,selection(getattr(a,"teams","")),getattr(a,"base",None))
    if a.cmd=="list":
        for i,g in enumerate(d["groups"],1):
            for t in g["teams"]:
                print(i,t["key"],t["bib"],t["name"],g["class"] or "班组未填",g["families"],t["status"],sep="\t")
        return
    if a.json and a.html and a.json.resolve()==a.html.resolve():
        raise ValueError("证书与打印单需使用不同路径")
    if any(b and b.resolve()==a.xml.resolve() for b in [a.html,a.json]):
        raise ValueError("输出不能覆盖输入 XML")
    if a.html: save(a.html,report(d).encode())
    encoded=json.dumps(d,ensure_ascii=False,indent=2).encode()
    if a.json: save(a.json,encoded)
    if not a.html and not a.json: print(encoded.decode())
    else: print(d["event"],"·",len(d["groups"]),"组 ·",sum(len(g["teams"]) for g in d["groups"]),"队次")

if __name__=="__main__":
    try: main()
    except (ValueError,OSError) as e:
        sys.exit(f"校样失败：{e}")
    except KeyboardInterrupt:
        sys.exit(0)
