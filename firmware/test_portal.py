"""Native regression test for the ESP8266 POST path. Run after build_release.py.
Use a host C++17 compiler. Network, flash and the Arduino String API are simulated;
the actual ESPAsyncWebServer parser and generated portal callbacks are compiled.
"""
from pathlib import Path
import argparse
import subprocess
import tempfile
import urllib.parse

parser = argparse.ArgumentParser()
base = Path(__file__).resolve().parent / "release-input"
parser.add_argument("--portal", type=Path, default=base / "components/captive_portal")
parser.add_argument("--library", type=Path)
parser.add_argument("--cxx", default="g++")
args = parser.parse_args()
lib = args.library or next((base / ".esphome").rglob("ESPAsyncWebServer/src/WebRequest.cpp")).parent

def read(path):
    return path.read_text(encoding="utf8")

def body(source, start):
    pos = source.index(start)
    return source[pos:source.index("\n}", pos) + 2]

def method(source, token):
    pos = source.index(token)
    return source[pos:source.index("\n  }", pos) + 4]

web = read(lib / "WebRequest.cpp")
api = read(lib / "ESPAsyncWebServer.h")
hdr = read(args.portal / "captive_portal.h")
cpp = read(args.portal / "captive_portal.cpp")
assert 'if (_contentType.startsWith(T_app_xform_urlencoded))' in web
assert 'else if (needParse)' in web
parse_gate = next(l for l in web.splitlines() if 'const bool needParse =' in l)
assert 'this->base_->add_handler_without_auth(this);' in cpp

code = r'''
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <vector>
#include <iostream>
#define ESPHOME_F(x) x
#define async_ws_log_e(x)
constexpr int HTTP_POST=1, HTTP_GET=2;
struct String : std::string {
  using std::string::string;
  String(const std::string &s): std::string(s) {}
  char charAt(size_t n) const { return n<size() ? at(n) : 0; }
  int indexOf(char c) const { return int(find(c)); }
  String substring(size_t i, size_t end=npos) const {return substr(i, end-i);}
  bool reserve(size_t n) { std::string::reserve(n); return true; }
  void concat(char c) {push_back(c);}
};
namespace asyncsrv { const String emptyString; }
const char *T_BODY="body";
struct AsyncWebParameter {
  String n,v; bool post;
  AsyncWebParameter(String a,String b,bool c): n(a),v(b),post(c) {}
  const String& name() const {return n;}
  const String& value() const {return v;}
  bool isPost() const {return post;}
  bool isFile() const {return false;}
};
struct AsyncWebServerRequest {
  std::vector<AsyncWebParameter> _params;
  size_t _contentLength=0,_parsedLength=0;
  String _temp,reply;
  int status=0,verb=HTTP_POST;
  bool header=true;
  int method() const {return verb;}
  String url() const {return "/wifisave";}
  bool hasHeader(String key) const {return header && key=="X-Setup";}
  void send(int n,String,String text){status=n;reply=text;}
  String urlDecode(const String&) const;
  void _parsePlainPostChar(uint8_t);
  const AsyncWebParameter *getParam(const char*,bool=false,bool=false) const;
};
namespace wifi {
  struct Device {
    String name,key; int saves=0;
    void save_wifi_sta(const char *n,const char *p){name=n;key=p;++saves;}
  } device;
  auto global_wifi_component=&device;
}
'''
code += body(web,'String AsyncWebServerRequest::urlDecode(')
code += body(web,'void AsyncWebServerRequest::_parsePlainPostChar(')
code += body(web,'const AsyncWebParameter *AsyncWebServerRequest::getParam(const char *name')
code += '\nstruct AsyncWebHandler {\n' + method(api,'virtual bool isRequestHandlerTrivial()')
code += '\nvirtual bool canHandle(AsyncWebServerRequest*) const=0;\n};\n'
code += 'struct CaptivePortal : AsyncWebHandler {\nbool active_=true;\n'
if "bool isRequestHandlerTrivial()" in hdr:
    code += hdr[hdr.index("bool isRequestHandlerTrivial()"):hdr.index("bool canHandle(")]
code += method(hdr,'bool canHandle(')
code += '\nvoid handle_wifisave(AsyncWebServerRequest*);\n};\n'
code += body(cpp,'void CaptivePortal::handle_wifisave(')
code += r'''
int main(int argc,char **argv){
  CaptivePortal handler;
  AsyncWebHandler *_handler=&handler;
  AsyncWebServerRequest req;
  std::string data=argv[1];
  req.header=std::string(argv[2])=="yes";
  req.verb=std::atoi(argv[3]);
  assert(handler.canHandle(&req));
  req._contentLength=data.size();
''' + parse_gate + r'''
  for(unsigned char c:data){
    ++req._parsedLength;
    if(needParse) req._parsePlainPostChar(c);
  }
  handler.handle_wifisave(&req);
  std::cout<<"parse="<<needParse<<" status="<<req.status<<" saved="<<wifi::device.saves<<std::endl;
  if(req.status!=std::atoi(argv[4]))return 1;
  if(req.status==200){
    assert(wifi::device.saves==1 && wifi::device.name==argv[5] && wifi::device.key==argv[6]);
    assert(req.reply=="Saved. Connecting...");
  }else assert(wifi::device.saves==0);
  handler.active_=false;
  assert(!handler.canHandle(&req));
}
'''
with tempfile.TemporaryDirectory(dir=base) as td:
    folder = Path(td)
    source, exe = folder / "post.cpp", folder / "post.exe"
    source.write_text(code,encoding="utf8")
    subprocess.run([args.cxx, "-std=c++17", "-static", str(source), "-o", str(exe)],check=True)
    def check(ssid, psk, status=200, header="yes", method="1"):
        fields = {"ssid":ssid}
        if psk is not None:
            fields["psk"]=psk
        data=urllib.parse.urlencode(fields,quote_via=urllib.parse.quote)
        subprocess.run([str(exe),data,header,method,str(status),ssid,psk or ""],check=True)
    check("Studio + 2.4G", "word+&=/ ?%")
    check("Guest","")
    check("Home", "short", 400)
    check("Home", None, 400)
    check("Home", "12345678", 400, header="no")
    check("Home", "12345678", 400, method="2")
    check("X"*33,"",400)
