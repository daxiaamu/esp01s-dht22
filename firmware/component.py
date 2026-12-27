# Build a local ESPHome override without modifying the installed Python package.
import gzip
from pathlib import Path
from importlib.util import find_spec

def put(file,s):
    if not file.exists() or file.read_bytes()!=s.encode(): file.write_bytes(s.encode())

def change(s,a,b):
    if s.count(a)!=1: raise RuntimeError("Unexpected ESPHome sources. Install the pinned version.")
    return s.replace(a,b)

def install(page, dst):
    src=Path(find_spec('esphome').origin).parent/'components/captive_portal'
    dst.mkdir(parents=True,exist_ok=True)
    blob=gzip.compress(page.encode(),compresslevel=9,mtime=0)
    put(dst/'captive_index.h','''#pragma once
#include "esphome/core/hal.h"
namespace esphome::captive_portal {
constexpr uint8_t INDEX_GZ[] PROGMEM = {
'''+''.join(','.join(str(a) for a in blob[k:k+32])+',\n' for k in range(0,len(blob),32))+'};\n}\n')
    put(dst/'__init__.py',(src/'__init__.py').read_text(encoding='utf8'))
    hdr=(src/'captive_portal.h').read_text(encoding='utf8')
    # ESPAsyncWebServer discards form bodies for trivial handlers. The SDK
    # portal defaults to GET, but our credentials travel only in the POST body.
    hdr=change(hdr,'  bool canHandle(','''  bool isRequestHandlerTrivial() const override { return false; }

  bool canHandle(''')
    hdr=change(hdr,'return this->active_ && request->method() == HTTP_GET;', '''return this->active_ && (request->method() == HTTP_GET ||
        (request->method() == HTTP_POST && request->url() == ESPHOME_F("/wifisave")));''')
    put(dst/'captive_portal.h',hdr)
    cpp=(src/'captive_portal.cpp').read_text(encoding='utf8')
    a=cpp.index('  const auto &ssid =')
    b=cpp.index('  request->send(200,',a)
    cpp=cpp[:a]+'''  // Use only form-body parameters. Do not echo credentials to the serial log.
  auto *n = request->getParam("ssid", true);
  auto *p = request->getParam("psk", true);
  if (request->method() != HTTP_POST || !request->hasHeader("X-Setup") || !n || !p) {
    request->send(400, ESPHOME_F("text/plain"), ESPHOME_F("Invalid request"));
    return;
  }
  if (n->value().length() == 0 || n->value().length() > 32 || p->value().length() > 64 ||
      (p->value().length() > 0 && p->value().length() < 8)) {
    request->send(400, ESPHOME_F("text/plain"), ESPHOME_F("Invalid settings"));
    return;
  }
  wifi::global_wifi_component->save_wifi_sta(n->value().c_str(), p->value().c_str());
'''+cpp[b:]
    # Register before the authenticated local dashboard; inactive unless the AP is running.
    cpp=change(cpp,'  this->disable_loop();','''  this->disable_loop();
  this->base_->add_handler_without_auth(this);
  this->initialized_ = true;''')
    cpp=change(cpp,'  req->send(response);','''  response->addHeader(ESPHOME_F("Cache-Control"), ESPHOME_F("no-store"));
  req->send(response);''')
    put(dst/'captive_portal.cpp',cpp)
