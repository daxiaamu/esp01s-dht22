# esp01s-dht22

ESP‑01S + DHT22 无线温湿度传感器。手机配网，局域网查看温湿度，支持 Home Assistant。仓库包含 ESPHome 固件、Windows 刷写工具和在线图文说明。

**[第一次使用，跟着图文指南走](docs/guide.md)** · [常见问题](docs/guide.md#step-7)

**v1.0.4 将 DHT22 的采样间隔从 15 秒缩短到 2 秒。** 每次成功读取后立即向 Home Assistant 上报温湿度，即使读数相同也会上报。旧设备需要重刷固件并重新配网。

工具先备份并校验，再擦除整片 Flash，清掉旧固件、Wi-Fi 设置和其他设备数据。手机直接连接免密热点 `DHT22-XXXX`，也可扫新版 `wifi.png`。选中家里的加密 Wi-Fi 后，再输入家庭 Wi-Fi 密码。局域网网页密码和 Home Assistant 加密密钥继续使用。

已经刷好固件？直接看[连接设备热点](docs/guide.md#step-3)、[手机配网与查看读数](docs/guide.md#step-4)、[接入 Home Assistant](docs/guide.md#step-5) 或[外壳装配](docs/guide.md#step-6)。

[下载 Windows 刷写工具和驱动](https://github.com/daxiaamu/esp01s-dht22/releases/latest/download/esp01s-dht22-Windows-x64.zip) · [所有版本与校验文件](https://github.com/daxiaamu/esp01s-dht22/releases)

> 本版已完成配网表单解析测试、手机页面模拟测试、Windows 离线自检和模拟刷写。尚未用真实模块验证本发布包的完整刷写流程。请核对模块类型和串口，保留原固件备份。

## 购买前对照这两块板

| ESP-01S Wi-Fi 模块 | ESP-01S DHT22 温湿度底板 |
|:---:|:---:|
| <img src="docs/guide/esp01s.jpg" width="295" alt="黑色 ESP-01S，板载天线，双排八针"> | <img src="docs/guide/dht22.jpg" width="295" alt="DHT22 底板，白色探头，黄色双排八孔插座，侧面 RST"> |
| 搜 `ESP-01S ESP8266EX 1MB` | 搜 `ESP-01S DHT22 温湿度模块 带底板` |
| 确认 **1 MB（8 Mbit）Flash** 和 **2×4 排针**。容量要看商品规格。 | 确认 **DHT22**、数据脚 **GPIO2**、**2×4 插座**。别选 DHT11 版、单独探头或三针小板。 |

[本项目底板正面实拍](docs/guide/board-front.jpg) · [背面丝印实拍](docs/guide/board-back.jpg) · [对照图来源 Sunhokey](https://id.made-in-china.com/co_sunhokey/product_Esp8266-Esp-01-Esp-01s-Esp01-Dht22-Am2302-Digital-Temperature-Humidity-Sensor-WiFi-Module-Replace-Sht11-Sht15-High-Precision_onoygsihg.html)

下单前确认套餐是否包含两块板。项目实物背面标有 `ESP-01S DHT22 V1.0`，正面有白色探头、黄色插座和侧边 RST 键。**USB 下载器另备**，只在刷写时使用。

## Windows 快速上手

<img src="docs/guide/hardware.svg" width="760" alt="左起为 ESP-01S 模块、刷写用 USB 下载器和运行用 DHT22 底板">

刷写时把 ESP‑01S 插到 USB 下载器上，日常使用时再移到 DHT22 底板上。每次插拔前先断电，按实物丝印核对 VCC 和 GND。详见[准备硬件](docs/guide.md#step-1)和[刷写步骤](docs/guide.md#step-2)。

1. 下载 Release 中的 `esp01s-dht22-Windows-x64.zip` 并全部解压。适用于 Windows 10 / 11 x64，ESP8266EX、1 MB Flash 和 GPIO2 数据线。
2. 断电后将 ESP‑01S 装入专用 USB 下载器并进入下载模式。双击 **温湿度传感器刷写工具.exe**，核对串口后点「备份并刷入」。仅在缺驱动时使用 CH340 / CH341 驱动按钮。
3. 校验通过后点「打开设备资料」。断电将模块移回传感器底板再供电。手机连上设备热点，提示无互联网时保持连接。若没有配网弹窗，打开 [配网页](http://192.168.4.1/)，选择 2.4 GHz 家庭网络并保存。
4. 如需 Home Assistant，在 ESPHome 集成中使用「连接说明.txt」里的主机名和密钥。与 Home Assistant 对时后，可通过 Last Sample 查看最近一次有效采样时间。

<img src="docs/guide/ready.png" width="430" alt="Windows 刷写工具已选中下载器"> <img src="docs/wifi.png" width="212" alt="手机选择家庭无线网络">

*图中串口和网络均为示例。配网成功后，手机切回家庭 Wi-Fi，打开「连接说明.txt」里的局域网面板。用户名为 `sensor`，密码使用同一份文件里的「网页密码」。*

**电脑上的资料会保留。** 请妥善保存 `%LOCALAPPDATA%\esp01s-dht22` 下的原设备资料，在同一 Windows 账户下重刷会复用网页密码和 HA 密钥。若手机仍要求输入热点密码，先忽略旧网络再重新连接。详见[使用说明](flasher/使用说明.txt)。

> 热点后缀为模块 MAC 末四位。开放热点上的配网页使用 HTTP，附近的人可能读取提交的家庭 Wi-Fi 密码或修改配网设置。请在可信环境中核对设备编号后配网。联网后热点自动关闭，失联时可能重新开启。

## 外壳与装配

外壳模型计划在 MakerWorld 单独发布，GitHub 仅展示装配效果和步骤。

<img src="docs/case.png" width="640" alt="温湿度传感器外壳和内部布局">

[图解装配顺序、走线和背面螺丝位置](docs/guide.md#step-6)

## 许可

- 原创代码采用 [GPL-3.0-only](LICENSE)。
- 外壳示意图采用 [CC BY-SA 4.0](enclosure/LICENSE.txt)。请署名 daxiaamu、注明修改并按相同许可分享改编作品。
- 原厂驱动及其他第三方组件遵循各自许可，详见 [NOTICE.md](NOTICE.md)。
