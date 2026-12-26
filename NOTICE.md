# 许可及第三方组件

Copyright © 2026 daxiaamu

- 本项目原创代码使用 GNU GPL 3.0（GPL-3.0-only），全文见根目录 LICENSE。对应版本源代码和构建脚本见 https://github.com/daxiaamu/esp01s-dht22/releases ，包括 firmware、flasher 目录。
- 外壳示意图（docs/case.png 及 docs/guide 下的 parts.png、interior.png、rear.png）使用 CC BY-SA 4.0。署名请保留 daxiaamu、项目链接 https://github.com/daxiaamu/esp01s-dht22 和许可链接 https://creativecommons.org/licenses/by-sa/4.0/ ，并标明改动。外壳许可原文见源码包 enclosure/LICENSE.txt。
- 工具与现场设备的适配受 Flash 容量、接线、供电和驱动影响。请查看使用说明和测试范围。

## 依赖及来源

本项目的许可不改变第三方组件各自的许可。

- 选购对照图 docs/guide/esp01s.jpg 和 docs/guide/dht22.jpg 取自 [Sunhokey 产品图集](https://id.made-in-china.com/co_sunhokey/product_Esp8266-Esp-01-Esp-01s-Esp01-Dht22-Am2302-Digital-Temperature-Humidity-Sensor-WiFi-Module-Replace-Sht11-Sht15-High-Precision_onoygsihg.html)，仅供辨认模块，版权归原权利人所有，不适用本项目代码或外壳示意图许可。board-front.jpg 与 board-back.jpg 为本项目底板实拍。

- 固件基于 ESPHome 2026.12.2，https://github.com/esphome/esphome/tree/2026.12.2 。构建时在本地复制并修改配网组件，不覆盖原安装。使用 ESP8266 Arduino Core，https://github.com/esp8266/Arduino 。
- Windows 包附 CPython 3.12.10（runtime/LICENSE.txt），https://www.python.org/downloads/release/python-31210/ 。所附 Python 库及具体版本列于 runtime/packages.json，各包元数据和许可位于 runtime/lib。源代码可在 https://pypi.org/ 对应项目版本的 Download files 下获取。
- esptool 5.7.0，GPL-2.0-or-later，https://github.com/espressif/esptool/tree/v5.7.0 。Windows 包包含其 Python 源码和 ESP8266 下载组件。其他直接依赖包括 pySerial 3.5、Segno 1.6.6。
- CH341SER.EXE 4.0 为 WCH 提供的独立驱动安装程序，版权属于 Nanjing Qinheng Microelectronics Co., Ltd.，仅随 Windows 工具包提供原厂签名文件，不属于本项目开源代码。原厂说明和下载 https://www.wch-ic.com/downloads/CH341SER_EXE.html 。文件 SHA-256 为 458c37bdafbe4ce3cd0baf728c232b4b765b36d7463956e9b94cdf099212cad1。
