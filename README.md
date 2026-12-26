# esp01s-dht22

ESP‑01S + DHT22 无线温湿度传感器。手机配网，局域网查看温湿度，支持 Home Assistant。仓库包含 ESPHome 固件、Windows 刷写工具和在线图文说明。

**[第一次使用，跟着图文指南走](docs/guide.md)** · [常见问题](docs/guide.md#step-7)

已经刷好固件？直接看[连接设备热点](docs/guide.md#step-3)、[手机配网与查看读数](docs/guide.md#step-4)、[接入 Home Assistant](docs/guide.md#step-5) 或[外壳装配](docs/guide.md#step-6)。

<img src="docs/case.png" width="640" alt="温湿度传感器外壳和内部布局">

[下载 Windows 刷写工具和驱动](https://github.com/daxiaamu/esp01s-dht22/releases/latest/download/esp01s-dht22-Windows-x64.zip) · [所有版本与校验文件](https://github.com/daxiaamu/esp01s-dht22/releases)

> 首版已完成固件编译、Windows 离线自检和模拟刷写测试。尚未用真实模块验证本发布包的完整刷写流程。请核对模块类型和串口，保留原固件备份。

## Windows 快速上手

<img src="docs/guide/hardware.svg" width="760" alt="左起为 ESP-01S 模块、刷写用 USB 下载器和运行用 DHT22 底板">

刷写时把 ESP‑01S 插到 USB 下载器上，日常使用时再移到 DHT22 底板上。每次插拔前先断电，按实物丝印核对 VCC 和 GND。详见[准备硬件](docs/guide.md#step-1)和[刷写步骤](docs/guide.md#step-2)。

1. 下载 Release 中的 `esp01s-dht22-Windows-x64.zip` 并全部解压。适用于 Windows 10 / 11 x64，ESP8266EX、1 MB Flash 和 GPIO2 数据线。
2. 断电后将 ESP‑01S 装入专用 USB 下载器并进入下载模式。双击 **温湿度传感器刷写工具.exe**，核对串口后点「备份并刷入」。仅在缺驱动时使用 CH340 / CH341 驱动按钮。
3. 工具会备份原固件，写入后校验。完成后打开设备资料，断电移回传感器底板再供电。手机扫描资料中的二维码。若没有配网弹窗，打开 [配网页](http://192.168.4.1/)，选择 2.4 GHz 无线网络。
4. 如需 Home Assistant，在 ESPHome 集成中使用「连接说明.txt」里的主机名和密钥。固件每 15 秒采样，最后采集时间需要 Home Assistant 同步时钟。

<img src="docs/guide/ready.png" width="430" alt="Windows 刷写工具已选中下载器"> <img src="docs/wifi.png" width="212" alt="手机选择家庭无线网络">

*图中串口和网络均为示例。配网成功后，手机切回家庭 Wi-Fi，打开「连接说明.txt」里的局域网面板。用户名为 `sensor`，密码使用同一份文件里的「网页密码」。*

每台设备按 MAC 末四位分配默认热点后缀。工具首次写入时用系统随机源生成热点密码、网页密码和 HA 加密密钥。资料在 `%LOCALAPPDATA%\esp01s-dht22`，同一电脑上的相同 Windows 用户重刷同一模块时复用。请妥善备份，不要上传设备资料。详见[使用说明](flasher/使用说明.txt)。

## 从源码编译

在 Python 3.12 虚拟环境中进入 firmware 目录，运行以下命令。

```sh
python -m pip install -r requirements.txt
python prepare.py
```

首次运行会生成 `local/settings.yaml` 和 `local/secrets.yaml`。编辑前者的 title、badge、ssid、node_name 和 friendly_name，可分别配置网页标题、型号标签、热点、主机名和 Home Assistant 显示名。默认值见 [settings.example.yaml](firmware/settings.example.yaml)。再次运行生成器不会覆盖已有设置或密钥。

```sh
python prepare.py
python -m esphome config local/device.yaml
python -m esphome compile local/device.yaml
```

配网页的 HTML、CSS、图标和交互全部本地加载。生成器从固定版本 ESPHome 中复制 captive_portal 到本地组件目录并嵌入压缩页面，不修改 Python 环境中的原组件。页面由 [portal.html.in](firmware/portal.html.in) 生成。更改标签只改变显示内容，替换硬件时还需修改 [device.yaml.in](firmware/device.yaml.in) 的引脚和传感器。

## 构建 Windows 发布包

使用 Windows x64、CPython 3.12、pip、.NET Framework 4.x 的 csc.exe 和 PowerShell 7。在仓库根目录运行以下命令。

```powershell
python -m pip install -r firmware/requirements.txt esptool==5.7.0 segno==1.6.6
python firmware/build_release.py
python flasher/test_worker.py firmware/release-input/sensor.dat
./flasher/package.ps1 -DriverFolder "C:\Drivers\CH341SER"
```

发布模板独立使用 firmware/release-input 配置，默认按 settings.example.yaml 初始化。SSID 和节点名保留同一四位后缀作为写入时的设备编号位置。发行工具创建每台设备独立的配置并按 ESP8266 Arduino 镜像格式计算校验值。不要将模板当作可裸刷固件。不要上传 local、release-input 或个人编译产物。

将 WCH 的 CH341SER.EXE 4.0 放入 DriverFolder 指定的目录。构建脚本检查签名，启动器在运行安装程序前核对 SHA-256。详见 [WCH 原厂下载页](https://www.wch-ic.com/downloads/CH341SER_EXE.html) 与 [第三方说明](NOTICE.md)。

## 3D 打印

[图解装配顺序、走线和背面螺丝位置](docs/guide.md#step-6)

外壳模型计划在 MakerWorld 单独发布。

## 许可

- 原创代码采用 [GPL-3.0-only](LICENSE)。
- 外壳示意图采用 [CC BY-SA 4.0](enclosure/LICENSE.txt)。请署名 daxiaamu、注明修改并按相同许可分享改编作品。
- 原厂驱动及其他第三方组件遵循各自许可，详见 [NOTICE.md](NOTICE.md)。
