---
title: LiteGrip
doc_id: ROljdsnbOo6Ld1xdhDGcYD0pnVs
wiki_node: CCaYwNqIDirNpskHUmAc6vilnue
heading_shift: 0
table_layout: 140,230,100,240,header; 199,378,238,header
image_layout: 720x607; 720x607
---

# LiteGrip

## 🚀 30-minute path

### 1｜Mount the gripper (about 10 minutes)

Fix the gripper → connect the 24 V power supply and the CAN bus (the 120 Ω terminator is built into the gripper, so no external one is needed) → connect 24 V last.

Mount everything first, then wire it, then power it on.

### 2｜Install the host application (about 5 minutes)

```bash
git clone https://github.com/nexform-tech/litegrip-studio.git
cd litegrip-studio
python3 -m pip install PyQt5 pyqtgraph numpy
./run_litegrip_studio.sh sim
```

Linux only for now, Python 3.10 or newer. Verify with the simulation first; no hardware needed.

### 3｜Connect the real device (about 5 minutes)

```bash
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 1000000 fd off
sudo ip link set can0 up
./run_litegrip_studio.sh gui
```

In the top bar press "Connect" → "Enable". The factory calibration ships with the gripper, so recalibration is normally not needed; recalibrate on the Calibration page if motion feels rough.

![image](assets/images/en-litegrip/doxcnaCkugTjszP9xh4tmULbmXd.png)

*(The image shows the built-in simulation; the real-device interface is the same, with the actual device in the top bar.)*

✅ The top bar shows "Connected" and "No fault", motion gate READY.

### 4｜Move it (about 5 minutes)

Drag the position slider or press "Open all / Close all"; "Grasp" closes and holds at the set gripping force; read position, force and status on the Status and Plots pages.

![image](assets/images/en-litegrip/doxcnZKSnN3nzSzoQ6qidjlGGbg.png)

✅ Motion is smooth and the readings follow the target; "Emergency stop (Esc)" disables and latches immediately.

The full procedure is in the Usage Tutorial, linked in the documentation table below.

## 📖 Product documentation

| **Document** | **About** | **Version · Date** | **PDF** |
| --- | --- | --- | --- |
| Usage tutorial | Unpacking, gripper and holder mounting, electrical connection, software installation and first use | V1.0.3 · 2026-11-06 | 📎 [LiteGrip-Usage-Tutorial.pdf](files/LiteGrip-Usage-Tutorial.pdf) |
| Product manual | Hardware, technical specifications, use and maintenance, FAQ | V1.3.0 · 2026-11-05 | 📎 [LiteGrip-Product-Manual.pdf](files/LiteGrip-Product-Manual.pdf) |
| Software development manual | Python / C++ / ROS 2 SDKs, simulation, CAN protocol | V1.2.0 · 2026-11-05 | 📎 [LiteGrip-Software-Development-Manual.pdf](files/LiteGrip-Software-Development-Manual.pdf) |
| LiteGrip Studio operation manual | Installation, interface, automatic calibration, command-line options | V1.0.1 · 2026-11-05 | 📎 [LiteGrip-Studio-Operation-Manual.pdf](files/LiteGrip-Studio-Operation-Manual.pdf) |
| Gripper assembly drawing | Two-dimensional assembly drawing with outline dimensions and the 2-M3 mounting holes | V1.0 · 2026-10-22 | 📎 [gripper-assembly.pdf](files/gripper-assembly.pdf) |
| Holder assembly drawing | Two-dimensional assembly drawing with outline dimensions and the 2-M3 mounting holes | V1.0 · 2026-10-22 | 📎 [holder-assembly.pdf](files/holder-assembly.pdf) |
| Dimensions with the gripper mounted | Outline dimensions of the arm with the LiteGrip gripper mounted | V1.0 · 2026-11-04 | 📎 [arm-with-gripper-dimensions.pdf](files/arm-with-gripper-dimensions.pdf) |
| Dimensions with the holder mounted | Outline dimensions of the arm with the LiteGrip holder mounted | V1.0 · 2026-11-04 | 📎 [arm-with-holder-dimensions.pdf](files/arm-with-holder-dimensions.pdf) |

These PDFs are generated from the source documents on each repository's `main` branch; the history is in that repository's commits.

## 💻 Software and development resources

The Python SDK is published on PyPI (`pip install litegrip-python`); the other components are source-only for now, with no prebuilt packages. The full version history is on each component's Releases page.

| **Purpose** | **Repository** | **About** |
| --- | --- | --- |
| Python SDK (recommended) | [litegrip-python](https://github.com/nexform-tech/litegrip-python) | Python ≥ 3.10, standard library only |
| C++ SDK | [litegrip-cpp](https://github.com/nexform-tech/litegrip-cpp) | C++17, no third-party dependencies |
| ROS 2 driver | [litegrip-ros2](https://github.com/nexform-tech/litegrip-ros2) | ros2_control hardware interface, ROS 2 Humble |
| MoveIt 2 configuration | [litegrip-moveit2](https://github.com/nexform-tech/litegrip-moveit2) | demo.launch.py demo configuration, dry_run by default |
| URDF model | [litegrip-description](https://github.com/nexform-tech/litegrip-description) | Single control-joint model, package name litegrip_description |
| ROS 1 driver | [litegrip-ros1](https://github.com/nexform-tech/litegrip-ros1) | Placeholder repository, no source or documentation yet |
| MuJoCo simulation | [litegrip-mujoco](https://github.com/nexform-tech/litegrip-mujoco) | MujocoGripper, interface compatible with the SDK |
| PyBullet simulation | [litegrip-pybullet](https://github.com/nexform-tech/litegrip-pybullet) | GripperSim with sim→real / real→sim examples |
| Isaac Sim simulation | [litegrip-isaacsim](https://github.com/nexform-tech/litegrip-isaacsim) | Isaac Sim node that can bridge the real CAN bus |
| Host application | [litegrip-studio](https://github.com/nexform-tech/litegrip-studio) | PyQt5 console; runs the built-in simulation without hardware |

See "Other languages and ecosystems" in the Software Development Manual (linked in the documentation table above) for more languages, simulation and embodied-AI support. All repositories are on the [GitHub organization page](https://github.com/nexform-tech). When used with a LITEARM SE arm, LiteArm Studio provides a Gripper page in the Linux build: enable, open, close, grasp and release, with live position, force, torque and temperature readings and a calibration check. The Windows build has no such page yet; use LiteGrip Studio or the SDK there.

## ☎️ Technical support

- GitHub Issues: [litegrip-python](https://github.com/nexform-tech/litegrip-python/issues) ｜ [litegrip-studio](https://github.com/nexform-tech/litegrip-studio/issues) ｜ [litegrip-docs](https://github.com/nexform-tech/litegrip-docs/issues)
- WeCom: the technical support group QR code ships with the product; ask sales for it as well.
- When reporting a problem, include: product model and serial number, SDK version, Python version, operating system and kernel version, CAN interface configuration, and the full exception and stack trace.

Related: [LITEARM SE documentation](https://pcn44ymr6k43.feishu.cn/wiki/MZHrwU2PmiV6nKkAlEvc61pinch) (using the arm with the gripper).
