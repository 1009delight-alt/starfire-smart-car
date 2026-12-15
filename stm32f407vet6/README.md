[项目首页](../README.md) · [源码索引](../docs/engineering.md#源码索引) · [测试结果](../docs/development.md)

# 比赛工程的构建与测试

## 先选对入口

- 主控使用立创天空星 STM32F407VET6。打开 [SkyStar.code-workspace](SkyStar.code-workspace)，通过 Keil Studio 和 CMSIS Solution 构建。[main.c](Core/Src/main.c) 中的 `APP_RUN_MODE` 默认为 `RUN_MODE_RACE`。
- 相机为 OpenMV4 H7 Plus。比赛入口是 [MAIN/main.py](../openmv4h7plus/MAIN/main.py)，相机端使用 UART3，主控端使用 UART5。测试目录和[历史脚本](../openmv4h7plus/history/README.md)不参与比赛。
- 当前版本使用固定相机、前向超声及 ST7735S 彩屏。文件名中的 `oled` 沿用早期命名。入库保持时间以 [config.h](Core/Inc/config.h) 中的 `CFG_PARK_HOLD_MS` 为准。默认使用双弧线绕障，折线方案仍可切换。

## 在 Windows 上构建

以下命令从仓库根目录运行。安装 VS Code 的 Arm Keil Studio Pack，按 [vcpkg 配置](vcpkg-configuration.json) 激活 Arm Tools Environment。构建脚本查找 Arm Compiler 6.24、CMSIS-Toolbox、CMake 和 Ninja。ST 的设备头文件与 HAL 源文件已经随工程提供，保留原有许可和版本记录。

在可使用 `cpackget` 的 PowerShell 中，将 [工程指定的两个 Pack](SkyStar.csolution.yml) 安装到工程的本地目录。首次安装需要网络，也可使用已下载的同版本 Pack 文件。

```powershell
Set-Location .\stm32f407vet6
$env:CMSIS_PACK_ROOT = Join-Path $PWD '.packs'
cpackget add ARM::CMSIS@6.3.0 Keil::STM32F4xx_DFP@3.1.1
.\scripts\build.ps1 -Configuration Debug
.\scripts\build.ps1 -Configuration Release -Rebuild
```

产物在 `out/SkyStar/SkyStar/Debug/` 和 `out/SkyStar/SkyStar/Release/`。本次使用已安装的 Pack 验证了全部 10 种 Debug 运行模式和默认比赛模式的 Release 构建。启动汇编使用旧版 armasm，构建会提示弃用警告。

比赛固件只适配本车的接线、编码器方向和标定参数。换车时先在架空状态下核对电机与编码器方向，再验证灰度极性、超声和相机视角。调试操作使用 PWLink2（CMSIS-DAP）与 pyOCD。

## 离线检查

以下命令从仓库根目录运行。主机测试使用 GCC 和 Python，合成场景脚本另需 Pillow、NumPy、SciPy。示例采用 Windows Python 3.13，依赖需安装在该解释器可见的环境中。

```powershell
.\stm32f407vet6\test\sim\run_sim.ps1
python -X utf8 -I stm32f407vet6/test/sim/mutate.py
.\stm32f407vet6\test\ui\run_ui.ps1
python -X utf8 -I openmv4h7plus/test/test_main_pc.py
py -3.13 -X utf8 -I openmv4h7plus/test/test_scene45.py
```

状态机回放使用真实控制逻辑与模拟外设。变异检查临时改动副本中的条件，检查回放能否发现错误。彩屏脚本生成 `test/ui/out/pages.png`。右前 45° 场景回放有四个已知识色失败，脚本因此返回非零退出码，详见[开发复盘](../docs/development.md)。

[合成素材](../openmv4h7plus/test/右前45度场景/标签.csv)已随仓库提供。下载后可在本地打开同目录的 `浏览.html`。如需重新生成，在单独的工程副本中从根目录依次运行 `tools/vision/make_angled_fixtures.py` 和 `tools/vision/add_repeat_scenes.py`，它们会写入或覆盖场景及标签。
