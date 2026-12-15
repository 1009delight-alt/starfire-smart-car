# 基于光电导航的智能移动测量小车

![星火杯智能小车示意图。第十四届星火杯全校第一，实车全程用时 41 秒。](assets/banner.svg)

**Starfire Intelligent Navigation Vehicle**

An autonomous four-wheel robot built around an STM32F407 and an OpenMV H7 Plus. It completed the course in **41 seconds**, taking **first place university-wide** in the 14th Starfire Cup.

**第十四届星火杯 · 赛题二 · 全校第一**　｜　实车全程 **41 秒**

[系统设计](docs/engineering.md) · [从约 75 秒到 41 秒](docs/development.md) · [车载屏幕预览](assets/display.png)

## 一圈赛道，五项任务

小车沿黑线出发，绕过障碍物，根据转向牌选择岔路，依次记录四个色块，最后找到车库并倒车入库。全程由车载控制器和相机协同完成。

![任务顺序为循迹出发、连续绕障、分岔选路、读取四色、倒车入库。](assets/mission.svg)

## 谁来决定小车往哪走？

灰度传感器负责看脚下的线，OpenMV 负责看前方的标志。到达分岔时，相机告诉主控应该选哪一侧，主控再从灰度阵列看到的两段黑线中选出目标，实时调整左右轮速。

![系统框图。灰度、超声和相机向 STM32F407 提供信息，主控驱动彩屏与电机，编码器反馈实际运动。](assets/architecture.svg)

## 绕过障碍后，怎样找回原线？

早期方案需要停车、原地转向，再斜着驶离主线。双弧线方案让小车在前进中转向。第一段向右绕出，第二段反向转弯，直到车头朝向原线。接下来直行找线，连续看到一条位置合适的窄线后，恢复循迹。

![俯视路径示意。小车沿第一段弧线向右绕出，第二段反向转弯，再斜向返回主线。](assets/avoidance.svg)

## 实车调试与验证

第一次跑完全程用时约 **75 秒**。正式比赛用时 **41 秒**。两次记录之间，项目调整了轮速控制、避障路径和视觉任务的切换时机。详细过程见[开发复盘](docs/development.md)。

![车载彩屏电脑模拟画面，从左到右为四色顺序、灰度采样和循迹调试。](assets/display.png)

*车载彩屏的电脑模拟预览。左侧显示四色记录，中间显示灰度读数，右侧对比目标与实际轮速。画面使用测试数据。*

本仓库用于展示项目成果与设计思路。控制程序、固件、调参表及原始调试资料保留在本地。
