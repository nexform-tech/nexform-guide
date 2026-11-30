---
title: LITEARM SE
doc_id: G3IjdtJ7doL1s0x9KbKcnZPxnrf
wiki_node: RsJPwDE1Ui0aEQkGjIgcyqbwn4D
heading_shift: 0
table_layout: 330,490,header; 140,230,100,240,header; 199,378,238,header
image_layout: 720x428; 720x428; 354x354
---

# LITEARM SE

LITEARM SE 是 NEXFORM ROBOTICS 的 7 自由度轻量级协作机械臂：本体 5.6 kg，工作半径 650 mm，重复定位精度 ±0.1 mm，有效负载 3 kg（最大 5 kg）。机械臂由板载控制板统一驱动，上位机通过一根 USB 线直连；支持 Python / C++ SDK、ROS 2、URDF 与 PyBullet / MuJoCo / Isaac Sim 仿真，适用于科研教育、AI 算法验证与轻量级自动化场景。

## 🚀 30 分钟跑通

### 1｜装机械臂（约 20 分钟）

[《机械臂使用教程》第 2–5 章](https://pcn44ymr6k43.feishu.cn/wiki/RsJPwDE1Ui0aEQkGjIgcyqbwn4D#doxcnEodZyFBKWp6IfLtlZXYVKg)

桌面固定读 2、3、5 章；立柱安装读 2、4、5 章。

**先装完，再接线，最后通电。**

### 2｜装上位机（约 2 分钟）

| 平台 | 下载 |
| --- | --- |
| Windows 64 位 | 📎 [litearm-studio-windows-amd64.exe](files/litearm-studio-windows-amd64.exe) |
| Ubuntu 22.04+ / Debian 12+ | 📎 [litearm-studio_amd64.deb](files/litearm-studio_amd64.deb) |

发布版已内置 Python、SDK 与界面，**无需安装 Python，也无需克隆源码**。 Windows 首次运行若提示“已保护你的电脑”：更多信息 → 仍要运行。

### 3｜连接并激活（约 3 分钟）

USB 连接 → 顶栏“已连接” → 设置 → 授权激活 → 填表提交。

![image](assets/images/litearm-se/doxcnmqDaSnMStDXnwdNg8XkIgc.png)

**未激活不能使能。首次激活需联网，换臂需重新激活。**

✅ 显示“已激活”。 ❌ “没有这台机器的凭据”：复制设备 UID 发给供应商。

### 4｜动一下（约 2 分钟）

控制台 → 使能 → 回零 → J1 速度 10–20% 点动 → 按 STOP 验证。

![image](assets/images/litearm-se/doxcn9QVPmCoQ1gcyFzyI3DYetg.png)

✅ 动作平滑，STOP 立即生效。 ⚠️ 清空工作范围，手放 STOP。

## 📖 产品文档

| **文档** | **简介** | **版本 · 日期** | **PDF** |
| --- | --- | --- | --- |
| 机械臂使用教程 | 开箱清点、桌面/立柱安装、末端工具安装、电气连接、软件安装与激活 | V1.2 · 2026-11-30 | 📎 [LITEARM-SE机械臂使用教程.pdf](files/LITEARM-SE机械臂使用教程.pdf) |
| 产品手册 | 硬件组成、技术规格、安全须知、常见问题 | V1.0.4 · 2026-11-18 | 📎 [LITEARM_SE产品手册.pdf](files/LITEARM_SE产品手册.pdf) |
| 软件开发手册 | Python / C++ / ROS 2 SDK、仿真、状态与报错 | V1.0.4 · 2026-11-18 | 📎 [LITEARM SE软件开发手册.pdf](<files/LITEARM SE软件开发手册.pdf>) |
| 末端连接件图纸 | 新版末端连接件（L1-Z1-08-1-B1）二维图纸，6061 铝合金 | V1.0 · 2026-11-03 | 📎 [LITEARM-SE末端连接件图纸.pdf](files/LITEARM-SE末端连接件图纸.pdf) |
| DH 参数 | 改进 DH（Craig/MDH）约定、七关节参数表与坐标变换 | V1.0 · 2026-11-03 | 📎 [LITEARM-SE DH参数.pdf](<files/LITEARM-SE DH参数.pdf>) |
| 机械臂专用安装底板尺寸 | 安装底板外形、M5/M4 孔位与 6061 材质标注 | V1.0 · 2026-11-04 | 📎 [机械臂专用安装底板尺寸.pdf](files/机械臂专用安装底板尺寸.pdf) |
| 机械臂安装法兰孔位 | 机械臂末端安装法兰孔位与尺寸 | V1.0 · 2026-11-04 | 📎 [机械臂安装法兰孔位.PDF](files/机械臂安装法兰孔位.PDF) |
| 末端安装尺寸 | 末端工具安装接口与 3.4 / 6.6 mm 槽位尺寸 | V1.0 · 2026-11-04 | 📎 [末端安装尺寸.PDF](files/末端安装尺寸.PDF) |
| 机械臂作业运动范围及角度 | 七轴作业包络与 ±90° / ±100° 角度标注 | V1.0 · 2026-11-04 | 📎 [机械臂作业运动范围及角度.PDF](files/机械臂作业运动范围及角度.PDF) |
| 机械臂下垂姿态活动范围 | 下垂姿态活动范围与包络 | V1.0 · 2026-11-04 | 📎 [机械臂下垂姿态活动范围.pdf](files/机械臂下垂姿态活动范围.pdf) |
| 机械臂安装夹爪后尺寸 | 机械臂安装 LiteGrip 夹爪后的外形尺寸 | V1.0 · 2026-11-04 | 📎 [机械臂安装夹爪后尺寸.PDF](files/机械臂安装夹爪后尺寸.PDF) |
| 机械臂安装夹持器后尺寸 | 机械臂安装 LiteGrip 夹持器后的外形尺寸 | V1.0 · 2026-11-04 | 📎 [机械臂安装夹持器后尺寸.PDF](files/机械臂安装夹持器后尺寸.PDF) |
| O6 灵巧手尺寸 | O6 灵巧手外形尺寸与 4-M3 安装孔 | V1.0 · 2026-11-04 | 📎 [O6灵巧手尺寸.PDF](files/O6灵巧手尺寸.PDF) |
| 灵心巧手尺寸 | 灵心巧手装在机械臂上的外形尺寸 | V1.0 · 2026-11-04 | 📎 [灵心巧手尺寸.pdf](files/灵心巧手尺寸.pdf) |
| 机械臂step模型 | 机械臂整机 STEP 三维模型 | V1.0 · 2026-11-06 | 📎 [机械臂step模型.STEP](files/机械臂step模型.STEP) |
| 相机支架安装使用方式 | 相机支架的安装步骤与使用方法 | V1.0.0 · 2026-11-09 | 📎 [相机支架安装使用方式.pdf](files/相机支架安装使用方式.pdf) |
| 立式立柱模型 | 承载机械臂的立式立柱整机 STEP 三维模型 | V1.0.0 · 2026-11-10 | 📎 [立式立柱模型文件.STEP](files/立式立柱模型文件.STEP) |
| 立式立柱总装配体外轮廓尺寸图 | 立柱总装配体的外轮廓尺寸与安装孔位 | V1.0.0 · 2026-11-10 | 📎 [立式立柱总装配体外轮廓尺寸图.pdf](files/立式立柱总装配体外轮廓尺寸图.pdf) |
| STM32 规格图 | STM32 装配体的外形尺寸、安装孔位与开孔尺寸 | V1.0 · 2026-11-20 | 📎 [STM32规格图.pdf](files/STM32规格图.pdf) |

## 💻 软件与开发资源

LiteArm Studio 的下载与安装见上方第 2 步；所有版本以 [GitHub Releases](https://github.com/nexform-tech/litearm-studio/releases) 为准。

| **用途** | **仓库** | **说明** |
| --- | --- | --- |
| 机械臂 SDK（Python，推荐） | [litearm-python](https://github.com/nexform-tech/litearm-python) | Python ≥ 3.9，仅依赖 pyserial |
| 机械臂 SDK（C++） | [litearm-cpp](https://github.com/nexform-tech/litearm-cpp) | C++，无第三方依赖 |
| 机械臂 SDK（JavaScript / TypeScript） | [litearm-js](https://github.com/nexform-tech/litearm-js) | JavaScript / TypeScript SDK |
| ROS 1 | [litearm-ros1](https://github.com/nexform-tech/litearm-ros1) / [litearm-moveit1](https://github.com/nexform-tech/litearm-moveit1) | ROS 1 驱动与 MoveIt 1 运动规划配置 |
| ROS 2 | [litearm-ros2-control](https://github.com/nexform-tech/litearm-ros2-control) / [litearm-moveit2](https://github.com/nexform-tech/litearm-moveit2) | ROS 2 Humble 驱动、ros2_control 硬件接口与 MoveIt 2 配置 |
| 仿真 | [litearm-mujoco](https://github.com/nexform-tech/litearm-mujoco) / [litearm-pybullet](https://github.com/nexform-tech/litearm-pybullet) / [litearm-isaacsim](https://github.com/nexform-tech/litearm-isaacsim) | MuJoCo、PyBullet、Isaac Sim 环境 |
| 遥操作 | [litearm-teleop-isomorphic](https://github.com/nexform-tech/litearm-teleop-isomorphic)/[litearm-vr](https://github.com/nexform-tech/litearm-vr.git) | 同构主从、VR摇操 |
| 具身智能 | [litearm-lerobot](https://github.com/nexform-tech/litearm-lerobot) / [litearm-vla](https://github.com/nexform-tech/litearm-vla) / [litearm-gpt6astra](https://github.com/nexform-tech/litearm-gpt6astra) / [LiteARM-AI-PyRUA-Lean](https://github.com/nexform-tech/LiteARM-AI-PyRUA-Lean) | LeRobot 驱动、VLA 策略与 RoboDojo 双臂评测 |
| Agent 集成 | [litearm-dsh](https://github.com/nexform-tech/litearm-dsh) / [litearm-hermes](https://github.com/nexform-tech/litearm-hermes) / [litearm-openclaw](https://github.com/nexform-tech/litearm-openclaw) | DeepSeek Harness、Hermes、OpenClaw 接入 |
| 工具与安装 | [litearm-setup](https://github.com/nexform-tech/litearm-setup) / [litearm-benchmark](https://github.com/nexform-tech/litearm-benchmark) | 安装指南、基准测试与力矩估计评估 |
| 上位机源码 | [litearm-studio](https://github.com/nexform-tech/litearm-studio) | LiteArm Studio |
| 文档源仓库 | [litearm-docs](https://github.com/nexform-tech/litearm-docs) | 产品手册与软件开发手册源文件 |
| URDF 模型 | [litearm-description · SE](https://github.com/nexform-tech/litearm-description/tree/main/SE/litearm_description) | URDF 与 STL meshes |

更多语言、仿真与具身生态（PyBullet / MuJoCo / Isaac Sim / LeRobot 等）见《软件开发手册》第 2.4 节。全部仓库见 [GitHub 组织主页](https://github.com/nexform-tech)。

## ☎️ 技术支持

- **GitHub Issues**：[litearm-studio](https://github.com/nexform-tech/litearm-studio/issues) ｜ [litearm-python](https://github.com/nexform-tech/litearm-python/issues) ｜ [litearm-docs](https://github.com/nexform-tech/litearm-docs/issues)
- **企业微信**：扫描下方二维码
- 反馈问题时请附上：软件版本、控制板固件版本、操作系统、复现步骤

![image](assets/images/litearm-se/doxcn16rkgD9QBTzDDzRGoeSL1b.webp)
