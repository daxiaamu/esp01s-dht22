"""Finalize our own ESP8266 build template with device-specific settings."""
import base64, hashlib, json, secrets, struct, zipfile
from pathlib import Path
from functools import reduce
from operator import xor

APP=4096
SIZE=APP+16
def crc_table_entry(i):
    v=i<<24
    for _ in range(8):
        v=((v<<1) ^ (0x04C11DB7 if v&0x80000000 else 0)) & 0xffffffff
    return v

TABLE=[crc_table_entry(i) for i in range(256)]
def crc8266(data):
    val=0xffffffff
    for b in data:
        val=((val<<8)&0xffffffff)^TABLE[(val>>24)^b]
    return val

def need(condition):
    if not condition:
        raise ValueError("固件模板或本地配置校验失败，已停止。")

def segments(buf,offset):
    need(buf[offset]==0xe9 and 0<buf[offset+1]<16 and buf[offset+2]==3)
    pos=offset+8
    spans=[]
    check=0xef
    for _ in range(buf[offset+1]):
        size=struct.unpack_from("<I",buf,pos+4)[0]
        start=pos+8
        pos=start+size
        need(pos<len(buf))
        spans.append((start,pos))
        check=reduce(xor,buf[start:pos],check)
    return spans,pos|15,check

def validate(raw):
    need(200000<len(raw)<0xf4000)
    _,idx,check=segments(raw,0)
    need(idx<APP and raw[idx]==check)
    buf=bytearray(raw)
    length,crc=struct.unpack_from("<II",buf,SIZE)
    buf[SIZE:SIZE+8]=bytes(8)
    spans,idx,check=segments(buf,APP)
    need(idx==len(buf)-1 and buf[idx]==check and length==len(raw) and crc8266(buf)==crc)
    return spans

def new_keys():
    return dict(setup=secrets.token_urlsafe(12),web=secrets.token_urlsafe(16),
                ha=base64.b64encode(secrets.token_bytes(32)).decode())

def provision(package,mac,keys):
    with zipfile.ZipFile(package) as z:
        meta=json.loads(z.read("layout.json"))
        data=bytearray(z.read("firmware"))
    need(hashlib.sha256(data).hexdigest()==meta["sha256"])
    spans=validate(data)
    fields=meta["fields"]
    need(set(fields) in ({"ssid","node","web","setup","ha","friendly"},{"ssid","node","web","setup","ha"}))
    need(len(mac)==6)
    suffix=mac.hex()[-4:].upper().encode()
    values={"setup":keys["setup"].encode("ascii"),"web":keys["web"].encode("ascii"),
            "ha":base64.b64decode(keys["ha"],validate=True)}
    occupied=set()
    for field,(start,size) in fields.items():
        end=start+size
        need(start>=SIZE+8 and any(lo<=start<end<=hi for lo,hi in spans))
        locations=set(range(start,end))
        need(not occupied.intersection(locations))
        occupied.update(locations)
        original=bytes(data[start:end])
        if field in ("ssid","node","friendly"):
            values[field]=original[:-4]+(suffix.lower() if field=="node" else suffix)
        need(len(values[field])==size)
        data[start:end]=values[field]
    # The Arduino core writes the application segment checksum before its length/CRC words.
    data[SIZE:SIZE+8]=bytes(8)
    _,end,check=segments(data,APP)
    data[end]=check
    struct.pack_into("<II",data,SIZE,len(data),crc8266(data))
    validate(data)
    return bytes(data),values["ssid"].decode(),values["node"].decode()
