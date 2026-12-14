# 眠光主板 V0.4 · PRECHECK 01

2026-12-14。用于有人值守的样机验证，待本版在线 PCB 和 SMT 分析、装配确认及首件实测。**未制造放行。** V0.3 PRECHECK04 的在线结果只对应旧板。

## 文件选择

- 在嘉立创 EDA 专业版导入 `Mianguang_V0.4.epro2`。请以独立工程打开，保留旧版。独立快照为同名 `.esch` 和 `.epcb`。原理图 PNG 与四页 PCB PDF 供查看。
- 全量 BOM 为 `BOM_Mianguang_V0.4.xlsx` 和同名 CSV，共 12 组 23 件。配套 `PickPlace_Mianguang_V0.4.csv` 含全部 23 个位号。U1 采购完整 XIAO ESP32C3 模块，排母及线束等见[外接件清单](外接件与装配BOM.csv)。
- 手动在线分析时使用 [Gerber](../preflight_v04/Mianguang_V0.4_DFM_PRECHECK_01.zip)、[SMT BOM](../preflight_v04/smt/BOM_SMT_Mianguang_V0.4.csv)、[SMT 坐标](../preflight_v04/smt/CPL_SMT_Mianguang_V0.4.csv)。Gerber 与本目录制板 ZIP 完全相同。请同时勾选 PCB 和 SMT，核对 14 个贴片位号。九个手工项见 [manual_assembly.csv](../preflight_v04/smt/manual_assembly.csv)。旧版坐标不可混用。
- `manifest.json` 绑定本目录文件的长度及 SHA-256。`native_checks.json` 保存原生严格检查与导出证据。详见[设计复核](../qa/v04/design_review.md)。

## 工艺与装配

FR-4 双层，66 × 56 mm，板厚 1.6 mm，铜厚 1 oz，绿油白字，目标**无铅喷锡**。四个 Ø2.7 mm 机械孔在 (5,5)、(61,5)、(5,51)、(61,51) mm，必须为 NPTH。钻孔文件有 34 个器件通孔、4 个过孔及 4 个非金属化孔。遇到“Pth无Pad”先核对文件名、孔径与坐标，交 CAM 确认。不得直接将安装孔改为金属化。

先回流 14 件贴片，再焊排针和 U1 的两条 1×7 排母。D1 阴极向左，D2 设计阴极向下，Q1 左侧单脚为 D，右下为 G。复核 D2 包装带方向、贴片库零度、工艺边和定位要求。U1 对照 14 脚位置检查，两排中心距 15.24 mm。右侧支架按 Ø5.6 mm 螺钉头建模，背面焊尾修整至不超过 3 mm，检查绝缘和焊点，装壳前再试插。

以下方 J1 为电源入口，从元件面读板。J2 由左到右为 5V_SYS、GND、雷达 RX、雷达 TX，雷达侧须按实物核线。JP2 为 MCU 发往雷达，JP3 为雷达发往 MCU。J3 第 1 脚为 5V_SYS，第 2 脚为受控低端，接 5 V 自带限流、功率不超过 0.5 W 的暖白灯板。J4 接常开按键。J5 依次为 3V3、GND、SDA、SCL，仅接 3.3 V 上拉。

## 首次调试

1. 断电切换跳帽。先不插模块，用限流电源检查极性、短路、5V_SYS、D1 后压降和 J2 引脚，再接负载。核实雷达串口电平与 3.3 V 接口兼容。
2. USB 烧录前断开外部 5 V，拔下 JP1、JP2、JP3。外供电与电脑 USB 同时联调时 JP1 保持断开，JP2、JP3 在断电时装好，确认两侧供电正常才执行 `radar on`。断开雷达电源前执行 `radar off`。
3. 仅外部供电时不接 USB，三个跳帽闭合。当前固件复位后仍需受控命令启用雷达，单独接电无法自行进入完整监测。安装确认和环境光标定均需实测，禁止把无数据当作离床。
