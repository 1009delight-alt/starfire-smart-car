[项目首页](../../README.md) · [当前比赛脚本](../MAIN/main.py)

# OpenMV 历史调试脚本

这些脚本用于追溯调试过程。相机安装方式、通信格式和识别参数曾经变化。复现当前比赛功能请使用上方的比赛脚本。

| 文件 | 用途与限制 |
| --- | --- |
| [uart_heartbeat.py](uart_heartbeat.py) | 原临时串口脚本，只发送心跳，不做识别。 |
| [early_main.py](early_main.py) | 早期视觉方案，文件开头的“正式”指当时的版本。 |
| [main_camera_TH_Y_trial.py](main_camera_TH_Y_trial.py) | 现场调试黄色阈值时保留的试验副本。 |
| [openmv_debug](../openmv_debug/) | 早期颜色与转向调试脚本及四份备份，不能直接替换比赛协议版本。 |
| [gimbal_debug.py](../gimbal_debug/gimbal_debug.py) | 历史云台台架调试。比赛方案已改用固定相机。 |
