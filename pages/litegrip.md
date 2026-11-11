---
title: LiteGrip
doc_id: OKQBdKSXIoWrIlxYmrzcWNVVnDf
wiki_node: WvSiwg83vioGP5k5KfncDmWhnUf
heading_shift: 0
table_layout: 140,230,100,240,header; 199,378,238,header
---

# LiteGrip

## 🚀 30 分钟跑通

### 1｜装夹爪（约 10 分钟）

固定夹爪 → 接 24 V 电源与 CAN 总线（夹爪内置 120 Ω 终端电阻，无需外接）→ 最后接 24 V。

先装完，再接线，最后通电。

### 2｜装上位机（约 5 分钟）

```bash
git clone https://github.com/nexform-tech/litegrip-studio.git
cd litegrip-studio
python3 -m pip install PyQt5 pyqtgraph numpy
./run_litegrip_studio.sh sim
```

目前只支持 Linux，需 Python 3.10 及以上。先用仿真验证，无需硬件。

### 3｜连接真机（约 5 分钟）

```bash
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 1000000 fd off
sudo ip link set can0 up
./run_litegrip_studio.sh gui
```

顶栏「连接」→「使能」。出厂标定随货提供，默认不需要重新标定；感觉使用不顺畅再到「标定」页重新标定。

![image](assets/images/litegrip/doxcnDNOIte0xs7YFN1ymnpSv2c.png)

*（图为内置仿真界面；真机界面相同，顶栏显示实际设备。）*

✅ 顶栏「已连接」「无故障」，运动闸门 READY。

### 4｜动一下（约 5 分钟）

拖位置滑块或点「全部张开 / 全部闭合」；「夹取」按设定夹持力闭合并保持；「状态」「曲线」页看读数。

![image](assets/images/litegrip/doxcnu2K2eVP8rytf1Mep0TWBye.png)

✅ 动作平滑、读数跟随目标；「急停 (Esc)」立即失能并闩锁。

完整步骤见[《使用教程》](https://pcn44ymr6k43.feishu.cn/wiki/WvSiwg83vioGP5k5KfncDmWhnUf#doxcnWCs7Tb1VTsWa8EtTZUp7Mg)。

## 📖 产品文档

| **文档** | **简介** | **版本 · 日期** | **PDF** |
| --- | --- | --- | --- |
| 使用教程 | 开箱清点、夹爪/夹持器安装、电气连接、软件安装与首次使用 | V1.0.3 · 2026-11-06 | 📎 [LiteGrip使用教程.pdf](files/LiteGrip使用教程.pdf) |
| 产品手册 | 硬件组成、技术规格、使用与维护、常见问题 | V1.3.0 · 2026-11-05 | 📎 [LiteGrip产品手册.pdf](files/LiteGrip产品手册.pdf) |
| 软件开发手册 | Python / C++ / ROS 2 SDK、仿真、CAN 协议 | V1.2.0 · 2026-11-05 | 📎 [LiteGrip软件开发手册.pdf](files/LiteGrip软件开发手册.pdf) |
| LiteGrip Studio 操作手册 | 安装、界面说明、自动标定、命令行选项 | V1.0.1 · 2026-11-03 | 📎 [LiteGrip Studio操作手册.pdf](<files/LiteGrip Studio操作手册.pdf>) |
| 夹爪装配体图纸 | 二维装配图，含外形尺寸与 2-M3 安装孔 | V1.0 · 2026-10-22 | 📎 [LiteGrip夹爪装配体图纸.pdf](files/LiteGrip夹爪装配体图纸.pdf) |
| 夹持器装配体图纸 | 二维装配图，含外形尺寸与 2-M3 安装孔 | V1.0 · 2026-10-22 | 📎 [LiteGrip夹持器装配体图纸.pdf](files/LiteGrip夹持器装配体图纸.pdf) |
| 机械臂安装夹爪后尺寸 | 机械臂安装 LiteGrip 夹爪后的外形尺寸 | V1.0 · 2026-11-04 | 📎 [机械臂安装夹爪后尺寸.PDF](files/机械臂安装夹爪后尺寸.PDF) |
| 机械臂安装夹持器后尺寸 | 机械臂安装 LiteGrip 夹持器后的外形尺寸 | V1.0 · 2026-11-04 | 📎 [机械臂安装夹持器后尺寸.PDF](files/机械臂安装夹持器后尺寸.PDF) |

以上 PDF 由各仓库 main 分支的源文档生成，历史版本见对应仓库的提交记录。

## 💻 软件与开发资源

Python SDK 已发布到 PyPI（pip install litegrip-python）；其余组件目前只提供源码，没有预编译安装包，完整版本历史见各组件的 Releases 页面。

| **用途** | **仓库** | **说明** |
| --- | --- | --- |
| Python SDK（推荐） | [litegrip-python](https://github.com/nexform-tech/litegrip-python) | Python ≥ 3.10，仅标准库 |
| C++ SDK | [litegrip-cpp](https://github.com/nexform-tech/litegrip-cpp) | C++17，无第三方依赖 |
| ROS 2 驱动 | [litegrip-ros2](https://github.com/nexform-tech/litegrip-ros2) | ros2_control 硬件接口，ROS 2 Humble |
| MoveIt 2 配置 | [litegrip-moveit2](https://github.com/nexform-tech/litegrip-moveit2) | demo.launch.py 演示配置，默认 dry_run |
| URDF 模型 | [litegrip-description](https://github.com/nexform-tech/litegrip-description) | 单总控关节模型，包名 litegrip_description |
| ROS 1 驱动 | [litegrip-ros1](https://github.com/nexform-tech/litegrip-ros1) | 占位仓库，暂无源码与文档 |
| MuJoCo 仿真 | [litegrip-mujoco](https://github.com/nexform-tech/litegrip-mujoco) | MujocoGripper，接口与 SDK 兼容 |
| PyBullet 仿真 | [litegrip-pybullet](https://github.com/nexform-tech/litegrip-pybullet) | GripperSim，含 sim→real / real→sim 示例 |
| Isaac Sim 仿真 | [litegrip-isaacsim](https://github.com/nexform-tech/litegrip-isaacsim) | Isaac Sim 节点，可桥接真机 CAN |
| 上位机 | [litegrip-studio](https://github.com/nexform-tech/litegrip-studio) | PyQt5 操作台，无硬件时跑内置仿真 |

更多语言、仿真与具身生态见[《软件开发手册》](https://pcn44ymr6k43.feishu.cn/wiki/WvSiwg83vioGP5k5KfncDmWhnUf#doxcnKAyNNyS0fDPESUm0vfU1Dc)「其他语言与生态」一节。全部仓库见[GitHub 组织主页](https://github.com/nexform-tech)。与 LITEARM SE 机械臂配合使用时，LiteArm Studio 已提供「夹爪」页（仅 Linux 版）：启用、开合、夹持与释放，并实时显示位置、力、力矩、温度，可做标定检查；Windows 版暂无此页，可用 LiteGrip Studio 或 SDK 控制。

## ☎️ 技术支持

- GitHub Issues：[litegrip-python](https://github.com/nexform-tech/litegrip-python/issues) ｜ [litegrip-studio](https://github.com/nexform-tech/litegrip-studio/issues) ｜ [litegrip-docs](https://github.com/nexform-tech/litegrip-docs/issues)
- 企业微信：技术支持群二维码随货提供，也可联系销售获取。
- 反馈问题时请附上：产品型号与序列号、SDK 版本、Python 版本、操作系统与内核版本、CAN 接口配置、完整异常信息与堆栈。

相关文档：[LITEARM SE 用户文档](https://pcn44ymr6k43.feishu.cn/wiki/RsJPwDE1Ui0aEQkGjIgcyqbwn4D)（机械臂本体与夹爪配合使用）。
