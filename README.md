# Trade Clock ｜ 外贸世界时钟

在 Windows 桌面同时查看 13 个地点的当地时间、国际电话区号和人民币参考汇率。无需注册，无广告，无需申请 API Key。

**[下载 Windows x64 免安装版](https://github.com/daodao25898-ui/trade-clock/releases/latest)** · [源码](widget.py) · [MIT 许可证](LICENSE)

## 快速开始

1. 在 Releases 的 Assets 下下载 TradeClock-Windows-x64.zip，解压后双击 TradeClock.exe。无需安装 Python。程序未签名，请核对发布页的 SHA256。
2. 每行下拉可选 42 个地点。美国可分别选择纽约、芝加哥和洛杉矶，自动处理夏令时。小屏幕可滚动查看。
3. 底部输入金额，从 33 种货币中任选两种。点 ⇄ 对调方向。点「窗口置顶」可边聊天边查看。

## 数据与隐私

- 时钟依赖电脑时间。参考汇率来自 [ExchangeRate-API](https://www.exchangerate-api.com/)，实际成交以银行或报价为准。
- 每小时检查数据是否到期。断网时使用上次成功下载的汇率，注意查看数据时间。首次离线使用没有外币汇率。
- 仅向 open.er-api.com 请求人民币基准汇率表。金额和所选城市不随请求发送。应用不含遥测。
- 设置、上次输入金额及汇率缓存位于 %LOCALAPPDATA%\TradeClock。重置请先关闭程序再移除此目录。卸载时另行删除解压文件夹。
- MIT 许可适用于项目代码。汇率数据受[服务方条款](https://www.exchangerate-api.com/docs/free)约束。

## Run from source

Free Windows desktop clock with a Chinese interface. Compare local times, calling codes and CNY exchange rates across 13 configurable rows. No account or API key required.

Use Python 3.10+ with Tk support on Windows.

~~~powershell
python -m pip install -r requirements.txt
python widget.py
~~~

Run offline checks on a graphical desktop and build a standalone executable.

~~~powershell
python test_clock.py
python -m pip install pyinstaller
python -m PyInstaller --windowed --onefile --collect-all tzdata --name TradeClock widget.py
~~~

The executable appears in dist. Include runtime licenses when redistributing binaries. To suggest a city, open an issue with the city, IANA time zone, currency and international calling code.
