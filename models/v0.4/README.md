# V0.4 主板配合模型

[打开 Blender 副本](Mianguang_Fit_V0.4.blend) · [实测模型尺寸和检查结果](geometry_checks.json) · [PCB 参考坐标](pcb_reference.json)

保留 V0.2 白色壳体、外置雷达、夜灯和两种安装支架，打印件仍用 [V0.2 的 11 个 STL](../v0.2/stl/)。四个场景更新 J2、JP2、JP3、C4、C5、R1、R3 以及雷达线束起点。内部 SR02 前缀用于匹配原壳零件。实际配合以到料试装为准，尤其要检查焊脚、支架螺钉、跳帽拔取和线束弯曲。

在仓库根目录、已安装 PCB QA 依赖和 Blender 的环境中，按顺序运行以下命令即可重建数字配合副本。第二条会重写 V0.4 副本，原始 V0.2 不变。

```sh
python3 pcb/qa/check_v04_layout.py
blender -b models/v0.2/Mianguang_Enclosure_V0.2.blend --python-exit-code 1 --python models/scripts/fit_pcb_v04.py
blender -b models/v0.4/Mianguang_Fit_V0.4.blend --python-exit-code 1 --python models/scripts/verify_fit_v04.py
```
