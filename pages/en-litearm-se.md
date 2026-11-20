---
title: LITEARM SE
doc_id: PJYPdMEdtoYp7YxNDocc6HjrnIb
wiki_node: MZHrwU2PmiV6nKkAlEvc61pinch
heading_shift: 0
table_layout: 330,490,header; 140,230,100,240,header; 199,378,238,header
image_layout: 720x428; 720x428; 354x354
---

# LITEARM SE

LITEARM SE is NEXFORM ROBOTICS' seven-degree-of-freedom lightweight collaborative arm: 5.6 kg of its own weight, 650 mm reach, ±0.1 mm repeatability and a 3 kg payload (5 kg maximum). The arm is driven entirely by its on-board control board, and the host computer connects over a single USB cable. It supports the Python and C++ SDKs, ROS 2, URDF and PyBullet / MuJoCo / Isaac Sim simulation, for research and education, AI algorithm validation and lightweight automation.

## 🚀 30-minute path

### 1｜Mount the arm (about 20 minutes)

[Chapters 2–5 of the Arm User Guide](https://pcn44ymr6k43.feishu.cn/wiki/MZHrwU2PmiV6nKkAlEvc61pinch#doxcnyFidzJRdEArKrhp3yXob4b)

For a desktop mount read chapters 2, 3 and 5; for a column mount read chapters 2, 4 and 5.

**Mount everything first, then wire it, then power it on.**

### 2｜Install the host application (about 2 minutes)

| Platform | Download |
| --- | --- |
| Windows 64-bit | 📎 [litearm-studio-windows-amd64.exe](files/litearm-studio-windows-amd64.exe) |
| Ubuntu 22.04+ / Debian 12+ | 📎 [litearm-studio_amd64.deb](files/litearm-studio_amd64.deb) |

The release bundles Python, the SDK and the interface, so **you do not need to install Python or clone the source**. If Windows shows "Windows protected your PC" on first run: More info → Run anyway.

### 3｜Connect and activate (about 3 minutes)

Connect the USB cable → the top bar shows "Connected" → Settings → License activation → fill in the form and submit.

![image](assets/images/en-litearm-se/doxcnRGdgk2FuLmOft3Vf1VGMZc.png)

**An unactivated arm cannot be enabled. The first activation needs a network connection, and a different arm needs a new activation.**

✅ It shows "Activated". ❌ "No credentials for this machine": copy the device UID and send it to your supplier.

### 4｜Move it (about 2 minutes)

Console → Enable → Home → jog J1 at 10–20% speed → press STOP to verify.

![image](assets/images/en-litearm-se/doxcn9OoRbVpFnXoZKIx83QkfOh.png)

✅ Motion is smooth and STOP takes effect immediately. ⚠️ Clear the workspace and keep a hand on STOP.

## 📖 Product documentation

| **Document** | **About** | **Version · Date** | **PDF** |
| --- | --- | --- | --- |
| Arm user guide | Unpacking, desktop and column mounting, end-effector mounting, electrical connection, software installation and activation | V1.1 · 2026-11-11 | 📎 [LITEARM-SE-user-guide.pdf](files/LITEARM-SE-user-guide.pdf) |
| Product manual | Hardware, technical specifications, safety notices, FAQ | V1.0.4 · 2026-11-18 | 📎 [LITEARM-SE-product-manual.pdf](files/LITEARM-SE-product-manual.pdf) |
| Software development manual | Python / C++ / ROS 2 SDKs, simulation, status and error codes | V1.0.4 · 2026-11-18 | 📎 [LITEARM-SE-software-development-manual.pdf](files/LITEARM-SE-software-development-manual.pdf) |
| End connector drawing | Dimensional drawing of the new end connector (L1-Z1-08-1-B1), 6061 aluminium | V1.0 · 2026-11-03 | 📎 [LITEARM-SE-end-connector-drawing.pdf](files/LITEARM-SE-end-connector-drawing.pdf) |
| DH parameters | Modified DH (Craig/MDH) convention, seven-joint parameter table and transforms | V1.0 · 2026-11-05 | 📎 [LITEARM-SE-dh-parameters.pdf](files/LITEARM-SE-dh-parameters.pdf) |
| Arm base plate dimensions | Base plate outline, M5/M4 hole pattern, 6061 material callout | V1.0 · 2026-11-04 | 📎 [arm-base-plate-dimensions.pdf](files/arm-base-plate-dimensions.pdf) |
| Mounting flange hole pattern | Hole pattern and dimensions of the arm end flange | V1.0 · 2026-11-04 | 📎 [mounting-flange-dimensions.pdf](files/mounting-flange-dimensions.pdf) |
| End mounting dimensions | End-effector interface with the 3.4 / 6.6 mm slot dimensions | V1.0 · 2026-11-04 | 📎 [end-mounting-dimensions.pdf](files/end-mounting-dimensions.pdf) |
| Working envelope and angles | Seven-axis working envelope with ±90° / ±100° angle callouts | V1.0 · 2026-11-04 | 📎 [workspace-envelope.pdf](files/workspace-envelope.pdf) |
| Drooping pose envelope | Range of motion and envelope in the drooping pose | V1.0 · 2026-11-04 | 📎 [drooping-envelope.pdf](files/drooping-envelope.pdf) |
| Dimensions with the gripper mounted | Outline dimensions of the arm with the LiteGrip gripper mounted | V1.0 · 2026-11-04 | 📎 [arm-with-gripper-dimensions.pdf](files/arm-with-gripper-dimensions.pdf) |
| Dimensions with the holder mounted | Outline dimensions of the arm with the LiteGrip holder mounted | V1.0 · 2026-11-04 | 📎 [arm-with-holder-dimensions.pdf](files/arm-with-holder-dimensions.pdf) |
| O6 dexterous hand dimensions | Outline dimensions and 4-M3 mounting holes of the O6 hand | V1.0 · 2026-11-04 | 📎 [o6-hand-dimensions.pdf](files/o6-hand-dimensions.pdf) |
| Lingxin dexterous hand dimensions | Outline dimensions of the Lingxin hand as mounted on the arm | V1.0 · 2026-11-04 | 📎 [lingxin-hand-dimensions.pdf](files/lingxin-hand-dimensions.pdf) |
| Arm STEP model | Whole-arm STEP 3D model | V1.0 · 2026-11-06 | 📎 [LITEARM-SE-step-model.STEP](files/LITEARM-SE-step-model.STEP) |
| Camera bracket guide | Mounting the camera bracket on the gripper or holder, and on the column | V1.0.0 · 2026-11-09 | 📎 [camera-bracket-guide.pdf](files/camera-bracket-guide.pdf) |
| Column STEP model | Whole-column STEP 3D model of the vertical column the arm mounts on | V1.0.0 · 2026-11-10 | 📎 [LITEARM-SE-column-model.STEP](files/LITEARM-SE-column-model.STEP) |
| Column assembly dimensions | Overall outline dimensions and mounting hole positions of the column assembly | V1.0.0 · 2026-11-10 | 📎 [column-assembly-dimensions.pdf](files/column-assembly-dimensions.pdf) |
| STM32 dimensions | Outline dimensions, mounting holes and cut-outs of the STM32 assembly | V1.0 · 2026-11-20 | 📎 [stm32-dimensions.pdf](files/stm32-dimensions.pdf) |

These PDFs are generated from the source documents on each repository's `main` branch; the history is in that repository's commits.

## 💻 Software and development resources

LiteArm Studio is downloaded and installed in step 2 above; [GitHub Releases](https://github.com/nexform-tech/litearm-studio/releases) is the authority for all versions.

| **Purpose** | **Repository** | **About** |
| --- | --- | --- |
| Arm SDK (Python, recommended) | [litearm-python](https://github.com/nexform-tech/litearm-python) | Python ≥ 3.9, pyserial only |
| Arm SDK (C++) | [litearm-cpp](https://github.com/nexform-tech/litearm-cpp) | C++, no third-party dependencies |
| Arm SDK (JavaScript / TypeScript) | [litearm-js](https://github.com/nexform-tech/litearm-js) | JavaScript / TypeScript SDK |
| ROS 1 | [litearm-ros1](https://github.com/nexform-tech/litearm-ros1) / [litearm-moveit1](https://github.com/nexform-tech/litearm-moveit1) | ROS 1 driver and MoveIt 1 motion planning configuration |
| ROS 2 | [litearm-ros2-control](https://github.com/nexform-tech/litearm-ros2-control) / [litearm-moveit2](https://github.com/nexform-tech/litearm-moveit2) | ROS 2 Humble driver, ros2_control hardware interface and MoveIt 2 configuration |
| Simulation | [litearm-mujoco](https://github.com/nexform-tech/litearm-mujoco) / [litearm-pybullet](https://github.com/nexform-tech/litearm-pybullet) / [litearm-isaacsim](https://github.com/nexform-tech/litearm-isaacsim) | MuJoCo, PyBullet and Isaac Sim environments |
| Teleoperation | [litearm-teleop-isomorphic](https://github.com/nexform-tech/litearm-teleop-isomorphic)/[litearm-vr](https://github.com/nexform-tech/litearm-vr.git) | Isomorphic leader-follower and VR teleoperation |
| Embodied AI | [litearm-lerobot](https://github.com/nexform-tech/litearm-lerobot) / [litearm-vla](https://github.com/nexform-tech/litearm-vla) / [litearm-gpt6astra](https://github.com/nexform-tech/litearm-gpt6astra) / [LiteARM-AI-PyRUA-Lean](https://github.com/nexform-tech/LiteARM-AI-PyRUA-Lean) | LeRobot driver, VLA policies and the RoboDojo dual-arm benchmark |
| Agent integration | [litearm-dsh](https://github.com/nexform-tech/litearm-dsh) / [litearm-hermes](https://github.com/nexform-tech/litearm-hermes) / [litearm-openclaw](https://github.com/nexform-tech/litearm-openclaw) | DeepSeek Harness, Hermes and OpenClaw integration |
| Tools and setup | [litearm-setup](https://github.com/nexform-tech/litearm-setup) / [litearm-benchmark](https://github.com/nexform-tech/litearm-benchmark) | Installation guide, benchmarks and torque estimation evaluation |
| Host application source | [litearm-studio](https://github.com/nexform-tech/litearm-studio) | LiteArm Studio |
| Documentation source | [litearm-docs](https://github.com/nexform-tech/litearm-docs) | Sources of the product manual and the software development manual |
| URDF models | [litearm-description · SE](https://github.com/nexform-tech/litearm-description/tree/main/SE/litearm_description) | URDF and STL meshes |

More languages, simulation and embodied-AI ecosystems (PyBullet / MuJoCo / Isaac Sim / LeRobot and others) are covered in section 2.4 of the Software Development Manual. All repositories are on the [GitHub organization page](https://github.com/nexform-tech).

## ☎️ Technical support

- **GitHub Issues**: [litearm-studio](https://github.com/nexform-tech/litearm-studio/issues) ｜ [litearm-python](https://github.com/nexform-tech/litearm-python/issues) ｜ [litearm-docs](https://github.com/nexform-tech/litearm-docs/issues)
- **WeCom**: scan the QR code below
- When reporting a problem, include: software version, control board firmware version, operating system and reproduction steps

![image](assets/images/en-litearm-se/doxcn4LWexP6glK4pTsU2rKqvYg.webp)
