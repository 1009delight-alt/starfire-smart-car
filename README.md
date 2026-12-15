# 基于光电导航的智能移动测量小车

![第十四届星火杯全校第一，实车全程 41 秒。右侧为小车俯视示意图。](assets/banner.svg)

**Starfire Intelligent Navigation Vehicle** · An STM32F407 and an OpenMV H7 Plus guide a four-wheel robot through an obstacle course, read a sequence of colors and reverse into a parking bay.

[主控入口](stm32f407vet6/Core/Src/main.c) · [任务状态机](stm32f407vet6/App/mission_fsm.c) · [OpenMV 程序](openmv4h7plus/MAIN/main.py) · [构建与测试](stm32f407vet6/README.md) · [下载固件](https://github.com/1009delight-alt/starfire-smart-car/releases/tag/v1.0.0)

第十四届星火杯赛题二要求小车沿黑线自主行驶。途中既要绕开障碍、按路牌选路，又要记下四个色块的先后顺序。抵达车库后，小车转动车身，使车尾对准库位，再倒车入库并停稳。

![任务按循迹、避障、选路、识色、入库的顺序进行。](assets/mission.svg)

## 行驶中怎样选路和避障？

小车把循迹和视觉识别分开处理。STM32F407 持续读取灰度与轮速，OpenMV 只处理当前赛段需要的标志。比如到了岔路，相机负责读箭头，主控负责从地面黑线中选出对应的分支。

避障时，早期方案需要停下来原地转向。后续方案让小车沿两段弧线连续行驶，再斜向找回主线。

![车辆自左向右行驶，从车身右侧绕过障碍，再斜向回到主线。](assets/avoidance.svg)

*俯视图中，车辆从左向右行驶。灰色虚线是地面黑线，青色实线和金色实线是两段转弯，青色虚线是直行找线的路段。*

## 从哪里读起？

- [系统设计](docs/engineering.md)　查看系统框图、轮速闭环和入库条件。
- [开发复盘](docs/development.md)　查看实车计时、调试屏图例和离线测试中的四个识色误判。
- [源码索引](docs/engineering.md#源码索引)　按功能定位比赛程序，另附[历史调试脚本](openmv4h7plus/history/README.md)和[视觉测试集](openmv4h7plus/test/右前45度场景/标签.csv)。

当前主控默认运行双弧线避障比赛模式。固件包按来源分别标注，历史标签 `v40s` 是版本名。
