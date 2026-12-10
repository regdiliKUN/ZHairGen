**简体中文** | [English](README.en.md) | [日本語](README.ja.md)

# ZHairGen（头发生成）

ZBrush 2022 / 2025 插件：在头皮上画遮罩，一键长出发束；之后可以随意手动调整，再一键更新截面、纹理和段数，调好的形状不会丢。默认生成**可直接 3D 打印的闭合实体**，面向手办制作。

A ZBrush 2022 / 2025 plugin that grows editable hair strands from a mask. Edit them freely, then press Update to rebuild the strands with new width / profile / grooves while keeping your shape. Strands are closed, printable solids by default.

![发丝纹理](docs/images/grooves.png)

<!-- GIF 占位 / GIF placeholder：录好后放到 docs/demo.gif，删掉下一行首尾的注释符号即可显示 -->
<!-- <p align="center"><img src="docs/demo.gif" width="720" alt="demo"></p> -->

> 觉得好用的话，点个 ⭐ Star 支持一下 · If you find it useful, please give it a ⭐ Star!

## 功能

- **遮罩生成**：遮罩区 = 发根分布区。可以一次长几十上百根，也可以只长 1–5 根大发片（打开「按遮罩定宽」，发束宽度自动铺满遮罩）。
- **改完还能更新**：用移动笔刷、Gizmo 弯曲曲线随便改形状后，点「更新发束」，保留走向、扭转和局部粗细，只重建截面。
- **发束形状**：长度、宽度、扁平度、发尖、发根宽、最宽处（两头尖中间宽的柳叶形发片）。
- **走向**：下垂、立起、散开、发散、聚拢、卷曲。
- **发丝纹理**：两层（粗沟 / 细沟）几何凹槽，顺着发束走向，打印不会丢；可以造型调好后再加。
- **每根发束一个多边形组**，方便单独隔离和调整。
- 发片模式：游戏用的单面发片（带 UV）。

| 柳叶形发片 | 发散 |
|---|---|
| ![](docs/images/leaf.png) | ![](docs/images/fan.png) |

## 安装

需要 Windows。

1. **计算程序**：下载 [ZHairGenEngine.zip](https://github.com/regdiliKUN/ZHairGen/releases/download/v1.1.0/ZHairGenEngine.zip)（v1.1.0 起未变，各版本通用），解压到仓库的 `dist` 文件夹（得到 `dist\ZHairGenEngine\ZHairGenEngine.exe`）；
   或者自己打包：装好 Python 3 + numpy + scipy + pyinstaller，运行 `build_engine.bat`。
2. 运行 `install.bat`，选语言（1 中文 / 2 English / 3 日本語，日文版 v1.1.1 新增）。计算程序会装到 `C:\ZHairGen`，插件放进 ZBrush 的 `ZStartup\ZPlugs64`。
   ZBrush 不在默认位置时：`install.bat zh "D:\你的\ZBrush 2025" 2025`。
3. 打开 ZBrush，按 `Ctrl+Shift+L` 加载 `ZStartup\ZPlugs64\ZHairGen.txt` 一次，以后启动会自动出现在 **Z插件 → 头发生成**。
   更新插件时先删掉同目录下旧的 `ZHairGen.zsc`，重启 ZBrush 再加载。

## 使用

1. 选中头部子工具，按住 Ctrl 在要长头发的地方画遮罩，点 **生成头发**，会新建子工具 `ZHair_编号`。
2. 不满意整体效果：改滑条，点 **重新生成**（同一块遮罩重新长）。
3. 手动调整后点 **更新发束** / **平滑发束**。重启 ZBrush 后先点 **读取参数** 把参数读回滑条。
4. 细分、DynaMesh、合并之后就不能再「更新」了，这些操作放到最后。

详细说明见 [docs/manual.html](docs/manual.html)（插件面板里的「使用说明」按钮也会打开它）。

## 目录

- `engine/` 计算程序（Python：numpy + scipy），`hairgen.py` 是核心，`hairgen_cli.py` 读 `job.txt` 写 `report.txt`
- `zscript/generate_plugin.py` 生成 ZScript 插件源码（中 / 英，2022 / 2025），输出在 `build/`
- `tests/` 引擎测试（`python tests/test_engine.py`、`python tests/test_v11.py`）
- `HANDOFF.md` 开发笔记和 ZScript 踩坑记录
