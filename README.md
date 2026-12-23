# MZM_ABC_RevE — 调制器自动偏置控制电路独立工作区（D 版基线 → E 版迭代）

建立时间：2026-12-18  
基线来源：`C:\Users\__WINUSER__\Desktop\Projects\资料整理`（D 版联调最小工程集合，原归档目录保持只读未改动）

---

## 1. 目录结构

```text
MZM_ABC_RevE_Claude\
├── README.md                          # 本说明
├── 00_打开BiasIC_Drive.cmd             # 在 Qucs-S 中以相对路径打开本工作区整机主图
├── setup_repo.py                      # 从 git 仓库恢复时运行一次（见第 9 节）
├── workspace\
│   ├── MZM_ABC_UVLO_D_prj\            # 可编辑工程：D 版 52 张 .sch + 13 张 .dpl + BtExtEE.inc，另有 E 版新增 4 张 .sch + 2 张 .dpl（见第 6 节）
│   └── user_lib\                      # 独立用户器件库副本（TSMC18.lib / MZMTemp.lib / MZMUVLO.lib）
└── sim\                               # 最小复跑脚本包（来自 rerun_kit.csv 的 116 份脚本与参考输入）
    ├── MZM_ABC_v1\                    # 基础环境与路径入口
    ├── MZM_Boot\                      # SPI 读码、原生 ngspice 封装与编码工具
    ├── MZM_Cal\                       # 双路 TIA 标定与选码脚本
    ├── MZM_LP_Comp\                   # 补偿与 Qucs-S 命令行导出/渲染封装
    ├── MZM_LP_Loop\Centered\          # 基准网表参考
    ├── MZM_LP_Stability\              # 局部环路稳定性脚本
    ├── MZM_OTA\                       # 误差放大器测试脚本
    ├── MZM_TIA_LP\                    # 低功耗双路 TIA 脚本与参考网表
    ├── MZM_RevE\                      # E 版：图纸生成 make_e.py、判据 check_e.py、复跑入口 rerun_e.py
    ├── MZM_Temp\                      # 温区检测与选码脚本
    └── MZM_UVLO\                      # D 版主控复跑菜单 rerun_d.cmd / rerun_d.py / check_kit.py
```

---

## 2. 隔离边界与仅有的外部只读依赖

- **所有原理图、用户器件库、仿真数据与输出均在本目录内读写**，不会修改 `资料整理`、`C:\Users\__WINUSER__\QucsWorkspace\MZM_ABC_UVLO_D_prj` 或 `C:\Users\__WINUSER__\Desktop\design\output`。
- **仅保留两处本机只读依赖**（按原归档规范不复制原厂 PDK 与安装包）：
  1. 仿真软件：`C:\Users\__WINUSER__\Desktop\design\tools\Qucs-S-26.2.0\bin\{qucs-s.exe, ngspice_con.exe}`
  2. 原厂工艺模型：`C:\Users\__WINUSER__\QucsWorkspace\models\TSMC18\{cmn018_assp_v1d3.l, cmn018_assp_v1d3_usage.l}`
- **迁移时仅对本目录副本做了最小路径解耦**：
  - 30 张含自定义库的 `.sch`：`<Lib>` 路径改为本目录 `workspace/user_lib/`。这是**含文件夹名的绝对路径**（当前为 `C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/`）。改名或移动本目录后，须对 `workspace\MZM_ABC_UVLO_D_prj` 和 `sim\MZM_UVLO\CandidateD\Qucs` 两处同步替换，并保持两处逐字节一致；
  - 13 张顶层 `.sch`：`<SPICEINIT>` 移除对旧 `QucsWorkspace/MZM_ABC_UVLO_D_prj` 的搜索路径，并补齐多级纯 ASCII 相对路径指向只读 `models/TSMC18`；
  - 7 个脚本（`run.py`、`local_return.py`、`compare.py`、`native.py`、`check_kit.py`、`rerun_d.py`、`rerun_d.cmd`）：重定向 `WORK`/`LIVE` 到本目录 `workspace`，并在无 `pdftoppm` 时保留 PDF 预览不报错；已同步刷新本地 `sim\MZM_UVLO\results\rerun_kit.csv`。

---

## 3. 日常使用方法

1. **打开原理图编辑**：双击 `00_打开BiasIC_Drive.cmd`（或手动进入 `workspace\MZM_ABC_UVLO_D_prj` 后通过 Qucs-S 打开）。
2. **环境与完整性自检**：
   ```powershell
   cd C:\Users\__WINUSER__\Desktop\Projects\MZM_ABC_RevE_Claude\sim\MZM_UVLO
   C:\Python39\python.exe -X utf8 -B check_kit.py --strict
   C:\Python39\python.exe -X utf8 -B rerun_d.py 7
   ```
3. **运行交互菜单或单项仿真**：双击 `sim\MZM_UVLO\rerun_d.cmd`，或命令行运行：
   ```powershell
   cd C:\Users\__WINUSER__\Desktop\Projects\MZM_ABC_RevE_Claude\sim\MZM_UVLO
   C:\Python39\python.exe -X utf8 -B -u rerun_d.py IcRampD
   ```
4. **命令行导出网表注意**：由于 Windows 下 Qucs-S CLI 的 `-i` / `-o` 参数遇到非 ASCII（中文用户名）绝对路径会产生乱码弹窗，手工调用 `qucs-s.exe` 时务必先把 `cwd` 切到目标目录再传入**纯英文相对文件名**（`rerun_d.py` 内部已按此方式处理）。

---

## 4. 迁移验证记录（2026-12-18）

- `check_kit.py --strict` 与 `rerun_d.py 7`：116 份本地脚本/参考输入、66 份工程图、3 个独立用户库、Qucs-S / ngspice 与只读 TSMC18 模型全部校验通过；
- `BiasIC_Drive.sch` 网表导出：成功导出 584,711 字节、39 个 `.SUBCKT`，确认不含任何旧工程路径残留；
- `rerun_d.py IcRampD` 端到端实测：6.1 s 完成（6,973 点，终点 6.2 ms；`go1 = 4930.000 µs`、`go2 = 5197.503 µs`），自动通过原判据并仅写入本目录 `workspace\MZM_ABC_UVLO_D_prj\IcRampD.dat.ngspice`。
- 以上三项均在目录改名前（原名 `MZM_ABC_RevE`）完成。`CandidateD\reruns\20261218_140245_994417` 是该次复跑的原样记录，其中图纸仍为旧路径，未改动。

- 补建空目录 `sim\MZM_UVLO\diagnostics\span`（2026-12-18）：`span_run.py` 导入时会在这里建子目录，迁移时没带上级目录 `diagnostics`。缺了它，`rerun_d.py` 跑 `BiasIC_DSpan/DWide/WWide` 时会在仿真结束后的判据阶段报 FileNotFoundError。判据本身不往这里写文件。

## 5. 目录改名后的路径修正（2026-12-18）

- 目录改名为 `MZM_ABC_RevE_Claude` 后，`<Lib>` 仍指向已不存在的 `…/Projects/MZM_ABC_RevE/workspace/user_lib/`。已将 `workspace\MZM_ABC_UVLO_D_prj` 与 `sim\MZM_UVLO\CandidateD\Qucs` 各 30 张 `.sch` 中的 560 处（共 1,120 处）统一替换为 `…/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/`。
- 只替换了路径前缀。去掉路径后各文件逐字节不变，CRLF 行尾保留，电路参数与连接未动。两处 66 份图纸、显示页及 `BtExtEE.inc` 仍逐字节一致，因此 `rerun_d.py 7` 只会把今后真正的电路改动列为“与本次归档不同”。
- `rerun_kit.csv` 只登记脚本和 7 份参考网表与表格，不含 `.sch`，无需刷新。
- 本次在 Linux 侧完成，未调用 Qucs-S。需在 Windows 上重新执行第 3 节的 `check_kit.py --strict`、`rerun_d.py 7` 和 `rerun_d.py IcRampD` 确认。
- Windows 复核已通过：三项检查均正常，`IcRampD` 复跑 `go1 = 4930.000 µs`、`go2 = 5197.503 µs`，新数据集与归档逐位相同（复跑目录 `CandidateD\reruns\20261218_150559_499791`）。

## 6. E 版：读码失败自动重读（2026-12-18）

**问题**：D 版在校验失败（`fault`）后，或保持期间寄存器被翻位后，加热一直关断，直到 `pgd` 重新上电才会再读。

**做法**：新增 `IcRetryE`，把送往主控 `IcMasterD` 的供电许可换成 `pgde = pgd 且非 rtry`。

- `fault` 上升 → `rtry` 置位 → `pgde` 拉低 → `IcWaitD` 撤销 `go` 并给计时电容放电。计数器、三组寄存器和 `load` 随 `go` 复位，`fault` 随之撤销，`safe` 保持加热钳位。
- `go` 为低且 `waitn` 放到约 0.6 V 以下后，`disc` 给约 0.2 pF 的栅电容充电，约 40 ns 后变高，`rtry` 释放。计时器从接近 0 V 重新计时，约 400 µs 后按上电时相同的 40 拍流程再读一帧。
- 置位优先：`fault` 有效时 `rtry` 不会释放。上电时 `go` 与 `waitn` 均为 0，锁存器确定为 0。欠压仍由 `pgd` 直接控制，与 D 版相同。
- 数据始终错误时每约 0.45 ms 重读一次，加热始终关断。不设重试次数上限。
- 新增器件：PMOS 0.4/4、NMOS 0.4/0.36 各一只，延迟电容 `MCdl` 为 NMOS 6/6 栅电容（D/S/B 接地），另复用 `BtInv` ×3、`BtNd2` ×3、`BtInv4` ×1。计时节点只多一只小 NMOS 的栅电容；检测支路的 PMOS 栅接 `go`，保持态没有新增静态电流。

**文件**：

- 新增 `IcRetryE.sch`；新增 `IcBootE.sch`，即 `IcBootD` 加 `Xretry`，`Xmaster` 的 pgd 引脚改接 `pgde`，端口与 D 版完全相同。`IcBootD.sch` 保留未改。
- 7 张整机图（`BiasIC_Drive/DLow/DRamp/DSpan/DWide/WWide/EN`）只把 `"IcBootD.sch"` 换成 `"IcBootE.sch"`，其余逐字节不变。`BiasIC_EN` 中读码模块的 pgd 引脚接 `arm`，E 版对 `arm` 同样门控。
- 新增测试图 `BootRetryE`（读码模块，3.2 ms）与 `BiasIC_RetryE`（整机闭环，220 ms，无电源跌落），各配 `.dpl`：
  - `BootRetryE`：0 至 560 µs 把 `so` 拉到地，首帧读到 00 00 00；1.4 ms 翻转高温字节 `d3`，同时把 `so` 拉低到 2.4 ms，期间的重读全部失败；之后应读对，码值 3/3/4。
  - `BiasIC_RetryE`：首帧读错；100 ms 翻转 `d3`，加热应很快关断，重读通过后从零开始重新锁定。
- `sim\MZM_RevE\`：`make_e.py` 生成以上图纸（D 版来源取 `CandidateD\Qucs` 快照，可重复运行；目标文件有手工改动时拒绝覆盖）；`schkit.py` 负责绘图和离线连线核对；`check_e.py` 是两张测试图的判据；`rerun_e.py` 是复跑入口；`generated\` 存放上次写出的副本。
- `CandidateD\Qucs` 快照未改，仍代表 D 版，因此 `rerun_d.py 7` 会把这 7 张整机图列为与归档不同，属预期。

**离线核对（Linux 侧，未用 Qucs-S 与 TSMC18 模型）**：

- 按 Qucs-S 坐标规则从 `.sch` 提取连线。先用 D 版 14 张图与归档导出网表对照，无差异；再查 E 版：`IcBootE` 与 `IcBootD` 只差 `Xmaster` 的 pgd→pgde 和新增的 `Xretry`；7 张整机图只差模块名；`BiasIC_RetryE` 与 `BiasIC_Drive` 只差电源波形、模块名、时间步网格、记录节点和注入。
- 取归档导出网表中的全部数字子电路，加上 E 版新单元，器件换成 level-1 近似模型，用 ngspice-44 跑读码模块：
  - 标称：只读一帧，码 3/3/4，`rtry` 不动作。
  - 按 `BootRetryE` 的方式注入：共 5 帧，第 2、5 帧通过。每次 `fault` 后 `rtry` 脉宽约 37 ns，释放时 `waitn` 约 2.4 mV，约 420 µs 后重新片选（同一模型上电等待 421.8 µs）。翻位后约 1 ns `valid` 撤销。
  - D 版同样注入：首帧失败后 `fault` 一直为高，不再读码。
  - `pgd` 中途跌落 20 µs：E 与 D 的读码顺序和码值相同。
  - 近似模型只说明逻辑顺序，时间与电压以 TSMC18 复跑为准。

**第一次 TSMC18 复跑（2026-12-18，延迟电容为 10×10 µm `Cmim`）**：

| 图 | 结果 |
|---|---|
| `BootRetryE` | 通过。5 帧依次为失败、通过、失败、失败、通过，码 3/3/4。上电 pgd 到 go 403.19 µs；每次重读 `rtry` 宽 57.3 ns，释放时 `waitn` 0.95 mV，402.74 µs 后片选。翻位后 2.07 ns `valid` 撤销。`valid` 为低时 `safe` 最低 1.750 V。 |
| `BiasIC_RetryE` | 通过。首帧失败，第二帧通过，85.30 ms 锁定；100 ms 翻位后 2.09 ns `valid` 撤销，0.018 µs 加热降到 0.1 mW 以下，446.3 µs 后重读通过，翻位后 84.76 ms 重新锁定。末 5 ms 相位偏差 −0.217°。 |
| `BiasIC_Drive` 回归 | 未完成。320.019 ms 处（VH 跌落使 pgd 下降、`go` 撤销、计时电容放电的时刻）ngspice 报步长过小，出错节点 `v.xboot.xretry.xcdl.xcore.vcurrmeascmim#branch`，即新增 MIM 内部的电流测量支路。 |

归档各次步长过小几乎都落在某只 `Cmim` 的 `vcurrmeascmim` 支路上；归档求解器对照中把计时电容换成固定电容后 8 例全部完成。`disc` 恰在掉电瞬间从 0 摆到 1.8 V，因此把延迟电容改为 NMOS 6/6 栅电容，与其余逻辑门同用 BSIM 模型。按 TSMC 波形驱动 `go`、`waitn` 并把局部 PMOS 强度标定到 TSMC 的 58.8 ns 后，`disc` 过 0.9 V 的时刻由 59.5 ns 变为 62.9 ns，释放时 `waitn` 仍低于 1 mV。该改动只换 `IcRetryE.sch` 中的一只器件。

**第二次 TSMC18 复跑（2026-12-18 夜，延迟电容为 6/6 栅电容）**：

| 图 | 结果 |
|---|---|
| `BiasIC_Drive` 回归 | 通过（`CandidateD\reruns\20261218_222518_841940`，约 88 分钟）。三段均读回 03 63 24，`fault` 未出现。校验 546.09 / 459.15 / 460.69 µs（D 版 546.00 / 459.08 / 460.63），锁定 84.857 / 84.768 / 84.776 ms（D 版 84.854 / 84.771 / 84.767），加热关断 14.406 / 19.000 µs 与 D 版相同。第三段 `done` 在 322460.692 µs，距 5 ns 细网格终点 0.31 µs（D 版 0.37 µs）。导出网表与本机 `--e-from-d` 转换结果逐行相同。 |
| `BootRetryE` | 通过（`CandidateD\reruns\20261219_183506_996304`，约 65 分钟）。5 帧依次为失败、通过、失败、失败、通过，码 3/3/4。上电 pgd 到 go 403.227 µs；每次重读 `rtry` 宽 59.3 ns，释放时 `waitn` 0.69 mV，402.80–402.90 µs 后片选。翻位后 2.07 ns `valid` 撤销，`safe` 最低 1.750 V。亚皮秒步 437 个、最小 45 fs（MIM 延迟电容那次为 1721 个、5.5 fs）。 |
| `BiasIC_RetryE` | 未完成（`CandidateD\reruns\20261219_195416_340920`）。100 ms 注入翻位、`fault` 置位的瞬间报步长过小，出错节点 `v.xboot.xmaster.xosc.xc0.xcore.vcurrmeascmim#branch`，与本机预跑完全相同。12-18 延迟电容为 MIM 的那次虽然通过，但同一时刻最小步长已到 0.125 fs，离中止只差一点；本机换成固定电容后，这一时刻最小步长为 1.06 ps。 |
| `BiasIC_RetryE`（固定电容模式） | 通过（`CandidateD\reruns\20261219_212053_984733`，约 41 分钟）。首帧失败后重读通过，校验 992.353 µs，85.303 ms 锁定；100 ms 翻位后 2.09 ns `valid` 撤销，0.018 µs 加热降到 0.1 mW 以下，446.417 µs 后重读通过，84.761 ms 重新锁定；末 5 ms 相位偏差 −0.217°。与本机固定电容预跑及 12-18 MIM 延迟电容那次的读数一致。 |
| `BiasIC_DLow`（固定电容模式） | 通过（`CandidateD\reruns\20261219_220657_460182`，约 68 分钟）。两段均读回 03 63 24，`fault` 未出现；校验 546.06 / 466.56 µs，锁定 84.965 / 84.876 ms，160 ms 掉压后 15.786 µs 加热降到 0.1 mW 以下。D 版归档为 546.03 / 466.52 µs、84.965 / 84.876 ms、15.785 µs。工艺电容的 Windows 复跑（`20261219_211424_519825`）于 162.02 ms 报步长过小（出错节点 `v.xcf0.xcore.vcurrmeascmim#branch`），与本机预跑时刻相同。 |
| `BiasIC_DSpan` | 通过（`CandidateD\reruns\20261219_233049_876928`，约 23 分钟）。读回 03 63 24，首次锁定 86.248 ms，许可中断 0 次，末段 −0.188°，回落后最大 0.248°；101,665 点，亚皮秒步 122，最小 6.35 fs。与本机预跑各边沿相差 ≤0.5 ns；比 D 版归档读码晚 50.7 ns，与 8.4 第 2 条一致 |
| `BiasIC_DRamp` | 通过（`CandidateD\reruns\20261220_154157_607002`，约 45 分钟）。03 63 24，校验 5492.88 µs，锁定 84.036 ms，末段 −0.338°；101,068 点，亚皮秒步 1357，最小 15.6 fs。比本机预跑早 0.48 µs：慢上电斜坡上 pgd 的过阈时刻两平台差 0.52 µs（D 版归档与 E 版之间也差 0.43 µs），计时本身只差 47 ns，与 `IcRampD` 的 go1 两平台差 352 ns 同类 |
| `BiasIC_EN` | 未完成（`CandidateD\reruns\20261220_164845_673642`）。1.71 ms `ready` 在 10 ns 内拉高、`arm` 随之上升的时刻，在 `v.xboot.xmaster.xosc.xc0.xcore.vcurrmeascmim#branch` 报步长过小（1.5×10⁻¹⁷ s）。本机工艺电容同一时刻最小步长 1.88 fs 勉强通过，D 版归档 36.4 fs。工作区原本没有 EN 数据集，失败后也没有生成 |
| `BiasIC_EN`（固定电容模式） | 通过（`CandidateD\reruns\20261220_200150_776622`，约 18 分钟）。片选 2105.748 µs，读回 03 63 24，校验 2149.348 µs，锁定 80.682 ms，加热比 VDD 起跌早 476.632 ns 关断；`fault` 0 次；124,411 点，亚皮秒步 32，最小 89 fs，1.71 ms 处最小 977 fs。与本机工艺电容相比片选早 21.4 ns、校验早 26.1 ns，与 8.6 的理论值一致 |
| `BiasIC_WWide` | 通过（`CandidateD\reruns\20261220_172518_351756`，约 55 分钟）。读回 03 63 24，首次锁定 86.248 ms，许可中断 0 次，末段 −0.188°，回落后最大 0.345°；202,413 点，亚皮秒步 122，最小 42.2 fs。与本机预跑各边沿相差 ≤0.2 ns，比 D 版归档读码晚 62.3 ns |
| `BiasIC_DWide` | 通过原判据（`CandidateD\reruns\20261220_183716_740418`，约 64 分钟）。两次读回 03 63 24，首次锁定 86.248 ms；回落误复位 1 次（D 版同样如此），GO 撤销 406.54 µs，从回落到重新锁定 86.154 ms，末段 −0.191°；224,899 点，亚皮秒步 245，最小 6.35 fs。与本机预跑各边沿相差 ≤0.5 ns，比 D 版归档两次读码晚 50.7 / 64.8 ns |

**在 Windows 上运行**：

```powershell
cd C:\Users\__WINUSER__\Desktop\Projects\MZM_ABC_RevE_Claude\sim\MZM_RevE
C:\Python39\python.exe -X utf8 -B -u rerun_e.py BootRetryE
C:\Python39\python.exe -X utf8 -B -u rerun_e.py BiasIC_RetryE
cd ..\MZM_UVLO
C:\Python39\python.exe -X utf8 -B -u rerun_d.py BiasIC_Drive
```

改用栅电容后，先跑 `rerun_d.py BiasIC_Drive` 与 `rerun_e.py BootRetryE`；`BiasIC_RetryE` 的重读逻辑与 `BootRetryE` 相同，可最后补跑。

- 前两项按 E 版判据检查，流程与 `rerun_d.py` 相同：在 `CandidateD\reruns\<时间>` 下复制工程后求解，通过才把数据集装回工作区。
- 第三项是回归：E 版在无故障时不应动作，原 D 版判据应照常通过，`fault` 不出现。读码时刻预计比 D 版晚不到 0.2 µs。其余整机图（DLow、DRamp、EN 等）可按需用 `rerun_d.py` 回归。
**固定电容模式（2026-12-19）**：工艺 MIM 下，E 版的 `fault` 置位和上电陡边沿处于 ngspice 步长中止的边缘（见 7.1）。`rerun_e.py --linear-mim 图名` 只在送进 ngspice 的网表里把 MIM 换成同值固定电容（实现见 `sim\MZM_RevE\linear_mim.py`），其余流程与 `rerun_d.py` 相同。E 版两张测试图和 D 版各整机图（`IcPinD` 除外）都可用。

- 正式图、工艺库、自检清单中的脚本都不改，`check_kit --strict` 不受影响。不加开关时行为与原来完全相同。
- 结果按 8.2 的条件可作正式结论（2026-12-19 定）。复跑目录中另存 `run_linear_mim.cir`（ngspice 实际读入的网表）和 `固定电容模式.txt`，`读数与复核.txt` 首行注明模式。判据通过时 `rerun_d.execute` 会照常把数据集装回工作区并提示“已更新”，随后脚本会把工作区数据集恢复为运行前的版本，本次数据集和 `.dpl` 留在复跑目录中查看。
- 离线核对（未跑仿真）：ngspice 看到的网表与原网表只差两只 MIM 外壳中的 `Xcore` 行，替换内容与本机已跑通的固定电容预跑逐字相同；自检清单 116 个文件的哈希不变。

cmd 下的写法（每条一行）：

```bat
cd /d C:\Users\__WINUSER__\Desktop\Projects\MZM_ABC_RevE_Claude\sim\MZM_RevE && C:\Python39\python.exe -X utf8 -B -u rerun_e.py --linear-mim BiasIC_RetryE
cd /d C:\Users\__WINUSER__\Desktop\Projects\MZM_ABC_RevE_Claude\sim\MZM_RevE && C:\Python39\python.exe -X utf8 -B -u rerun_e.py --linear-mim BiasIC_DLow
```

- 回退到 D 版：把 7 张整机图中的 `"IcBootE.sch"` 改回 `"IcBootD.sch"`，或从 `CandidateD\Qucs` 复制原图。

## 7. Linux 侧预跑（Claude 用，2026-12-18）

Claude 的 Linux 沙箱可以用 TSMC18 模型跑 Windows 导出的网表，先排查问题，再请你在 Windows 上做正式复跑。

- 模型取自根目录 `tsmc18.zip` 中的 `models/hspice`，解到沙箱的 `~/opt/tsmc18/hspice`，不放回本仓库。
- ngspice-47 用官方源码（SourceForge，MD5 与官方一致）编译，开关与 Windows 版相同（XSPICE、OSDI、KLU、CIDER、PREDICTOR、PSS、OpenMP），装在 `~/opt/ngspice-47`；系统自带的 44.2 未动。`ngspice_mathfunc.inc` 取自 Qucs-S 26.2.0 源码。
- 入口为 `sim\MZM_RevE\ng47_local.py`：运行方式与 `sim_native.run_export` 相同，用同一套 D 版（`readback_u`）或 E 版（`check_e`）判据检查结果。
- `--linear-mim`：与 Windows 上 `rerun_e.py --linear-mim` 共用 `linear_mim.py`，替换内容相同。
- `--e-from-d`：把归档的 D 版整机导出网表改成 E 版后再跑。两版导出网表只差三处（`IcBootD` 换成 `IcRetryE` + `IcBootE`，顶层实例改名），已核对：用它从 D 版 `BiasIC_Drive` 网表得到的结果，与 Windows 上导出的 E 版网表逐行相同。`IcRetryE` 的内容写在脚本里，改 `make_e.py` 中这个单元时要同步。
- 判据直接调用 `rerun_d.brief`（D 版各图）或 `check_e.check`（E 版测试图），与 Windows 复跑脚本相同。
- 校准：`IcRampD` 两边都用 SPARSE 1.3，但结果不逐位相同。go2 一致（5197.503 µs），go1 为 4930.351 µs，Windows 为 4930.000 µs。原因是编译器和数学库不同，末位差异会改变自适应步长。因此本机结果只用来预判，回归结论以 Windows 为准。

### 7.1 本机预跑结果（2026-12-18）

PDK MIM 指正式图所用的工艺电容；固定电容指 `ng47_local.py --linear-mim` 生成的数值对照，正式图和库都没有改。

| 用例 | 电容模型 | 本机结果 | 说明 |
|---|---|---|---|
| D 版 BiasIC_Drive | PDK MIM | 通过 | 读数与归档在打印精度内一致，34 个边沿最大相差 0.34 ns |
| E 版 Drive，Cdl 用 MIM | PDK MIM | 320.019 ms 步长过小 | 时刻和出错节点与 Windows 逐字一致 |
| E 版 Drive，Cdl 用栅电容 | PDK MIM | 通过 | 锁定 84.863 / 84.768 / 84.776 ms |
| E 版 BootRetryE，Cdl 用 MIM | PDK MIM | 1.4 ms 步长过小 | Windows 上通过，所以本机这张图不能用来预判 |
| E 版 BootRetryE，Cdl 用栅电容 | PDK MIM | 1400.06 µs 步长过小 | 同上，以 Windows 结果为准 |
| D 版 BiasIC_Drive | 固定电容 | 通过 | go 比 PDK 版早约 21 ns；亚皮秒步从 151 降到 41 |
| E 版 Drive，Cdl 用栅电容 | 固定电容 | 通过 | 亚皮秒步 37 个，最小 71 fs |
| E 版 BootRetryE，Cdl 用栅电容 | 固定电容 | 通过 | 4 次重读，rtry 59.3 ns，释放时 waitn 0.68 mV；最小步长 169 fs |
| E 版 DRamp / DSpan / DWide / WWide / EN（`--e-from-d`） | PDK MIM | 通过 | 读数与 D 版归档相同或只差几十 ns；DWide 的回落误复位 D 版本来就有 |
| E 版 DLow（`--e-from-d`） | PDK MIM | 162.02 ms 步长过小 | 第二次上电、pgd 过 0.95 V 时，出错节点为振荡器 MIM |
| D 版 DLow | PDK MIM | 通过 | 与归档逐项相同，说明上一行是 E 版引入的数值负担 |
| E 版 DLow（`--e-from-d`） | 固定电容 | 通过 | 校验 546.06 / 466.56 µs，锁定 84.965 / 84.876 ms，与 D 版相同 |
| E 版 BiasIC_RetryE | PDK MIM | 100 ms 步长过小 | 翻位后 fault 置位、pgde 拉低的瞬间；Windows 上（Cdl 为 MIM 时）通过 |
| E 版 BiasIC_RetryE | 固定电容 | 通过 | 锁定 85.303 ms，翻位后 84.761 ms 重新锁定，与 Windows 首次复跑一致 |

- 步长过小的根因：PDK 的 MIM 电容值里含 `v(top,bottom)` 和 `temper`，ngspice 会把它改写成 1 µF 辅助电容加电流测量支路（见源码 `inpcom.c` 的 `b_transformation_wanted`）。电路里某个事件一旦逼出亚皮秒步长，所有 MIM 的这条支路都难以收敛，报错的就总是某只 MIM，哪怕它本身没在动。
- `--linear-mim` 保留 PDK 的面积/周长公式、温度系数（按网表 `.temp` 先算成数值）和角点系数 `cmimbb_2p0_mimfac`，只去掉 0–1.8 V 内不到 0.03% 的电压系数和失配项。
- E 版上电后发出 go 比 D 版晚约 65 ns（Cdl 用 MIM 或栅电容都一样），Drive 第三次读码在 5 ns 细网格内的余量从 0.37 µs 降到约 0.31 µs。

## 8. 当前基线（2026-12-19 定，12-20 完成 Windows 回归，12-23 加入核心电源 RC 图）

后续改动以本节为准：先与这里的文件指纹核对，改完再与这里的参考读数对比。

### 8.1 设计基线：E 版 = D 版 + 读码失败自动重读

- 改动只在读码模块：新增 `IcRetryE`（延迟电容为 `MCdl` NMOS 6/6 栅电容），`IcBootE` = `IcBootD` + `Xretry`，主控的 pgd 改接 `pgde`。7 张整机图只把 `IcBootD.sch` 换成 `IcBootE.sch`。
- 2026-12-23 新增整机图 `BiasIC_DWideRC`（核心电源 RC，见 8.7），芯片内部电路不变，原有图纸指纹不变。
- 图纸由 `sim\MZM_RevE\make_e.py` 从 `CandidateD\Qucs` 快照生成，工作区与 `generated\` 副本逐字节相同。不要手改生成的图，改 `make_e.py` 后重新生成。
- 文件指纹（SHA-256 前 12 位）：

| 文件 | 指纹 | 文件 | 指纹 |
|---|---|---|---|
| `IcRetryE.sch` | `1fb5b7a0d3f0` | `IcBootE.sch` | `cbf35a1eb92d` |
| `BootRetryE.sch` | `53ae2fffc26d` | `BiasIC_RetryE.sch` | `546aa90a893b` |
| `BiasIC_Drive.sch` | `80a20815db09` | `BiasIC_DLow.sch` | `a242451c7655` |
| `BiasIC_DRamp.sch` | `805706a12820` | `BiasIC_DSpan.sch` | `a53d7567fc58` |
| `BiasIC_DWide.sch` | `35c5be7d1c61` | `BiasIC_WWide.sch` | `0552e4353b61` |
| `BiasIC_EN.sch` | `fe83e9efd2f0` | `make_e.py` | `6f640afc7966` |
| `rerun_e.py` | `2483bc31ca6d` | `linear_mim.py` | `050848bbaefc` |
| `check_e.py` | `289ad6b558f6` | `ng47_local.py` | `6bb8ec711b62` |
| `BiasIC_DWideRC.sch` | `259bf9e15053` | `BiasIC_DWideRC.dpl` | `0982c136fb80` |

  12-23 加入 RC 图后，`make_e.py`、`rerun_e.py`、`check_e.py`、`ng47_local.py` 的指纹有更新；原两张重读图的判据没有改。

  同日建仓库前，把工艺参数移出了脚本：`linear_mim.py` 改为运行时从本机工艺库读 MIM 系数，`rerun_e.py` 和 `ng47_local.py` 随之改了调用，三者指纹再次更新。用四次正式固定电容复跑（`RetryE`、`DLow`、`EN`、`DWideRC`）的导出网表重新生成，除复跑流程另行改写的前两行外，与当时 ngspice 读入的网表逐行相同，正式结论不变。新脚本还没有在 Windows 上运行过，下次用固定电容模式前先核对一次（几秒，不做仿真）：

```bat
cd /d C:\Users\__WINUSER__\Desktop\Projects\MZM_ABC_RevE_Claude\sim\MZM_RevE && C:\Python39\python.exe -X utf8 -B linear_mim.py
```

- D 版保留：`IcBootD.sch` 与 `CandidateD\Qucs` 快照未改。另 6 张子图（`IcRampD`、`UvCompareD`、`IcPermitD`、`IcPinD`、`IcSizeD`、`IcWindowD`）不含读码模块，E 版不影响，沿用归档结果。回退方法见第 6 节末尾。

### 8.2 仿真流程基线

- 环境：Windows 上 Qucs-S 26.2.0 + ngspice-47，TSMC18 `cmn018_assp_v1d3` TT 角，`.temp 70`，仿真选项与归档相同。`check_kit.py --strict` 通过，自检清单 116 个文件的哈希不变；`sim_native.py`、`rerun_d.py`、`rerun_u.py` 在清单内，不要改。
- 验收规则：
  1. 先用工艺电容跑：D 版整机图用 `rerun_d.py 图名`，E 版测试图用 `rerun_e.py 图名`。
  2. 若在某只 MIM 的 `vcurrmeascmim` 支路报“步长过小”，改用 `rerun_e.py --linear-mim 图名`。结果不进工作区，复跑目录里有 `固定电容模式.txt` 标明。
  3. 固定电容结果的验收口径（2026-12-19 定，依据见 8.6）：同时满足以下三条即算正式通过。
     - 同一张图先用工艺电容跑过，且中止原因是某只 MIM 的 `vcurrmeascmim` 支路步长过小，不是别的报错。
     - 判据通过，且与同一电路（没有时取最接近的电路）的工艺电容参考读数相比：读码时刻差 ≤0.1 µs，锁定时间差 ≤0.02 ms，码值、帧序和 `fault` 次数相同。8.6 中同一电路的实测差别为读码时刻 ≤0.03 µs、锁定 ≤0.008 ms，都不到限值的一半。
     - 复跑目录有 `固定电容模式.txt`，本节和 8.3 注明“固定电容口径”。
     不适用于 MIM 失配的蒙特卡洛分析，也不适用于以电容电压非线性本身为对象的分析。
- Linux 预跑：`ng47_local.py` 只供提前排查。对整机图的预判与 Windows 四次一致（Drive 两版、RetryE、DLow）；`BootRetryE` 本机算不过去而 Windows 能过，以 Windows 为准。

### 8.3 参考读数

| 图 | 状态（复跑目录） | 参考读数 |
|---|---|---|
| `BiasIC_Drive` | Windows 工艺电容通过（`20261218_222518_841940`） | 三段 03 63 24；校验 546.09 / 459.15 / 460.69 µs；锁定 84.857 / 84.768 / 84.776 ms；加热关断 14.406 / 19.000 µs；末段 −0.216° |
| `BootRetryE` | Windows 工艺电容通过（`20261219_183506_996304`） | 5 帧：败、过、败、败、过，码 3/3/4；上电 pgd 到 go 403.227 µs；`rtry` 59.3 ns；释放时 `waitn` 0.69 mV；重读间隔 402.80–402.90 µs；翻位后 2.07 ns `valid` 撤销；`safe` 最低 1.750 V |
| `BiasIC_RetryE` | **正式通过（固定电容口径）**：Windows 固定电容 `20261219_212053_984733`；工艺电容 100 ms 中止（`20261219_195416_340920`）。对照 12-18 MIM 延迟电容版（工艺电容，电路略有不同）：首次校验差 0.04 µs，翻位后重读差 0.09 µs（主要来自延迟电容改动，`rtry` 由 57.3 ns 变为 59.3 ns），锁定差 0.001 ms | 校验 992.353 µs，锁定 85.303 ms；翻位后 2.09 ns `valid` 撤销，0.018 µs 加热降到 0.1 mW 以下；446.417 µs 后重读通过，84.761 ms 重新锁定；末 5 ms −0.217° |
| `BiasIC_DLow` | **正式通过（固定电容口径）**：Windows 固定电容 `20261219_220657_460182`；工艺电容 162.02 ms 中止（`20261219_211424_519825`）。对照 D 版归档（工艺电容）：校验差 ≤0.04 µs，锁定差 0 | 两段 03 63 24；校验 546.06 / 466.56 µs；锁定 84.965 / 84.876 ms；掉压后 15.786 µs 加热关断 |
| `BiasIC_DRamp` | Windows 工艺电容通过（`20261220_154157_607002`）；比本机预跑早 0.48 µs，来自慢斜坡上 pgd 过阈的平台差 | 读回 03 63 24；校验 5492.88 µs（本机 5493.36 µs）；锁定 84.036 ms；末段 −0.338° |
| `BiasIC_DSpan` | Windows 工艺电容通过（`20261219_233049_876928`，约 23 分钟）；与本机预跑各边沿相差 ≤0.5 ns | 读回 03 63 24；片选 505.237 µs，读码结束 548.649 µs；首次锁定 86.248 ms；许可中断 0 次；末段 −0.188°；回落后最大 0.248° |
| `BiasIC_DWide` | Windows 工艺电容通过原判据（`20261220_183716_740418`）；与本机预跑各边沿相差 ≤0.5 ns | 回落误复位 1 次（D 版同样如此）；GO 撤销 406.54 µs；从回落到重新锁定 86.154 ms |
| `BiasIC_WWide` | Windows 工艺电容通过（`20261220_172518_351756`）；与本机预跑各边沿相差 ≤0.2 ns | 首次锁定 86.248 ms；许可中断 0 次；末段 −0.188°；回落后最大 0.345° |
| `BiasIC_EN` | **正式通过（固定电容口径）**：Windows 固定电容 `20261220_200150_776622`；工艺电容 1.71 ms 中止（`20261220_164845_673642`，MIM 支路）。对照本机工艺电容：片选差 0.021 µs，校验差 0.026 µs，锁定差 0，码值和 `fault` 次数相同 | 片选 2105.748 µs（本机工艺电容 2105.769 µs）；校验 2149.348 µs（2149.374 µs）；锁定 80.682 ms；加热比 VDD 起跌早 476.632 ns 关断 |
| `BiasIC_DWideRC` | Windows 工艺电容通过（`20261223_151917_614704`，约 18 分钟）；与本机预跑各边沿相差 ≤0.002 ns。固定电容对照也通过（`20261223_153834_386708`，与本机相差 ≤0.07 ns） | 读回 03 63 24；pgd 162.309 µs，片选 567.500 µs，校验 610.912 µs（固定电容 610.886 µs）；锁定 86.322 ms；108 mV 回落 GO 无中断，回落后最大 0.342°，末段 −0.188°；上游短路 705.1 ns 后 GO 撤销，比芯片 VDD 降到 1.70 V 早 378.2 ns；加热 0.724 µs 关断 |

固定电容口径的三张图（`RetryE`、`DLow`、`EN`）按设计不把数据集装回工作区，正式波形和 `.dpl` 在各自的复跑目录里。工作区 `workspace\MZM_ABC_UVLO_D_prj` 中没有 `DLow`、`EN` 的数据集；`BiasIC_RetryE.dat.ngspice` 是固定电容复跑前的旧版（12-18，延迟电容还是 MIM），不代表当前电路。

### 8.4 已知问题与限制

1. **工艺 MIM 的数值边缘**：E 版的 `fault` 置位和上电陡沿使 ngspice 改写后的 MIM 辅助支路需要飞秒级步长。`RetryE`、`DLow`、`EN` 用工艺电容会中止（`EN` 在 1.71 ms `arm` 拉高时，节点为主控振荡器的 `xosc.xc0`），12-18 能跑过的那次 `RetryE` 最小步长也只有 0.125 fs。电路功能不受影响，固定电容下全部通过。边沿实测（Windows `RetryE` 波形 `20261219_212053_984733`，10–90%）：上电时 pgd 上升 12.84 ns，`pgde` 只用 0.31 ns，滞后 pgd 0.29 ns；`fault` 置位后 0.26 ns `rtry` 置位，0.77 ns `pgde` 拉低（下降 0.13 ns），59.9 ns 后释放（上升 0.15 ns）。D 版 pgd 的下降沿为 0.41–0.49 ns。
2. **E 版上电等待比 D 版长约 65 ns（1.6×10⁻⁴）**。这不是重读锁存器造成的：上电时 `rtry` 为 0，`disc` 早已充高，`pgde` 紧跟 pgd。对比两版 Drive 的 `waitn`（均为 Windows 工艺电容波形）：计时开始前 E 版 `waitn` 就多负 0.064 mV（−1.403 对 −1.339 mV），折合约 30 ns；其余约 33 ns 在 `waitn` 升过 0.3–0.6 V 时累积，这正是挂在 `waitn` 上的 `MDn`（0.4/0.36）开始导通、栅电容变大的区间。两部分都与 `MDn` 有关，前一部分的具体耦合路径要仿真才能定。
   各图读码在 5 ns 细网格窗口内的余量（读码从 csb 下降到 done 上升）：

   | 图 | 读码 | 窗口前余量 D → E | 窗口后余量 D → E |
   |---|---|---|---|
   | Drive | 0 / 162 / 322 ms | 0.55 / 0.64 / 1.18 → 0.65 / 0.70 / 1.25 µs | 1.01 / 0.92 / 0.37 → 0.91 / 0.85 / **0.31** µs |
   | DLow | 0 / 162 ms | 0.59 / 8.08 → 0.62 / 8.13 µs | 15.97 / 8.48 → 15.94 / 8.44 µs |
   | DRamp | 5.45 ms | 9.62 → 9.75 µs | 6.78 → 6.64 µs |
   | DSpan、WWide | 0.5 ms | 约 3.2 µs | 约 13.4 µs |
   | DWide | 0.5 / 110 ms | 3.19 / 16.76 → 3.24 / 16.82 µs | 13.40 / 29.83 → 13.35 / 29.76 µs |
   | EN | 2.1 ms | 10.73 → 10.77 µs | 17.66 → 17.63 µs |
   | RetryE（仅 E） | 0.5 / 0.95 / 100.4 ms | 0.60 / 13.92 / 7.98 µs | 0.96 / 7.65 / 8.58 µs |

   只有 Drive 第三段偏紧，其余均有 0.6 µs 以上。E 版读码整体后移 34–137 ns（DRamp 最多），都在窗口内。
3. `DWide` 的回落误复位是 D 版原有行为，不是 E 版引入的。核心电源从 1.89 V 在 100 ns 内回落到 1.782 V 时，芯片会误判欠压并重新上电，约 86 ms 后才重新锁定；快速掉电时 GO 撤销也可能偏晚。两者都可以用片外 RC 解决，见 8.7。
4. 重读不设次数上限：数据始终错误时，每约 0.45 ms 重读一次，期间加热保持关断。

### 8.5 后续待办

1. ~~Windows 回归 9 张图~~：2026-12-20 全部正式通过。工艺电容：`Drive`、`BootRetryE`、`DSpan`、`DRamp`、`WWide`、`DWide`；固定电容口径：`RetryE`、`DLow`、`EN`。12-23 新增的 `BiasIC_DWideRC` 用工艺电容正式通过。
2. ~~定下固定电容结果的验收口径~~：2026-12-19 已定，见 8.2 第 3 条。
3. 可选：在电路上放缓 `pgde` 的边沿，争取用工艺电容也能跑通 `RetryE`、`DLow`、`EN`。这需要新的仿真，动手前先确认。放缓 `pgde` 会让掉电时 GO 晚撤销 1–2 ns：不加 8.7 的 RC 时，部分角点的余量不到 1 ns，经不起再晚；加 RC 后最差余量在 90 ns 以上，不再受此限制。所以先定 RC，再考虑这一项。
4. 核心电源 RC（8.7）：仿真已完成，`BiasIC_DWideRC` 在 Windows 上正式通过。待在板级原理图上落实，并确认上游电源的实际回落幅度和速度不超过 108 mV、100 ns。
5. 断电后的输入保护还没有验证：现有模型没有 ESD 管，EEPROM 又与芯片共用 vdd，看不出倒灌。选定焊盘和 ESD 单元后再仿真。在那之前，READY、EEPROM 和片选上拉应与芯片取自同一路 1.8 V（在 RC 上游），READY、SO 和片选各串约 1 kΩ，不直接接 3.3 V 信号（片选的理由和读码余量见 8.7）。

### 8.6 固定电容与工艺电容对比（2026-12-19，只用已有结果）

**模型差别**：固定电容保留 PDK 的面积/周长公式、温度系数（按 `.temp 70` 先算成数值）和角点系数 `cmimbb_2p0_mimfac`，去掉两项：

| 去掉的项 | 大小 | 影响 |
|---|---|---|
| 电压系数（工艺库参数 `pvc1`、`pvc2`） | 1.8 V 时不到 0.03% | 计时电容充到约 0.9 V，约 403 µs 的计时理论上早 22.6 ns |
| 失配项（工艺库参数 `factmis`） | 计时电容 1σ 不到 0.01% | 实测差值与只算电压系数的理论值相差不到 2 ns，在这些仿真里可忽略；固定电容模式不能用来做 MIM 失配的蒙特卡洛 |

ngspice 把工艺 MIM 改写成 1 µF 辅助电容加电流测量支路，固定电容就是普通线性电容。

**同一电路、同一平台**（本机；工艺电容与 Windows 归档相差 ≤0.3 ns）：

| 图 | 读数 | 工艺电容 | 固定电容 |
|---|---|---|---|
| D 版 Drive | 校验 µs | 546.00 / 459.08 / 460.63 | 545.97 / 459.06 / 460.60 |
| | 锁定 ms | 84.854 / 84.771 / 84.767 | 84.860 / 84.776 / 84.773 |
| | 加热关断 µs | 14.405 / 19.000 | 14.406 / 19.000 |
| | go 时刻差（固定 − 工艺） | — | −20.9 / −22.6 / −21.3 ns（理论 −22.6 ns） |
| | 亚皮秒步 / 最小步长 | 151 / 8.4 fs | 41 / 80.7 fs |
| E 版 Drive | 校验 µs | 546.06 / 459.15 / 460.69 | 546.04 / 459.12 / 460.67 |
| | 锁定 ms | 84.863 / 84.768 / 84.776 | 84.855 / 84.774 / 84.770 |
| | 加热关断 µs | 14.406 / 19.000 | 14.406 / 19.000 |
| | go 时刻差（固定 − 工艺） | — | −19.3 / −22.9 / −21.2 ns |
| | 亚皮秒步 / 最小步长 | 360 / 7.6 fs | 37 / 70.7 fs |

三段末段相位均为 −0.216°，判据结论相同。

**工艺电容跑不完或只能跨平台比的图**：

| 图 | 工艺电容 | 固定电容 |
|---|---|---|
| BootRetryE | Windows 通过：上电 403.227 µs，重读间隔 402.848 / 402.895 / 402.804 / 402.811 µs，`rtry` 59.3 ns，`waitn` 0.69 mV；亚皮秒步 437，最小 45 fs | 本机通过：403.205 µs，402.827 / 402.903 / 402.828 / 402.827 µs，59.3 ns，0.68 mV；亚皮秒步 31，最小 169 fs。各次 go 相差 −47 至 +36 ns（含平台差） |
| RetryE | 栅电容版 100 ms 中止；12-18 的 MIM 延迟电容版通过（校验 992.311 µs，锁定 85.304 ms，重读 446.331 µs，重锁 84.761 ms），但 100 ms 处最小步长 0.125 fs | Windows：992.353 µs，85.303 ms，446.417 µs，84.761 ms；亚皮秒步 47，最小 110 fs。本机与 Windows 的 go 相差 ≤4.5 ns |
| DLow | E 版 162.02 ms 中止；D 版归档：校验 546.03 / 466.52 µs，锁定 84.965 / 84.876 ms，关断 15.785 µs | Windows：546.06 / 466.56 µs，84.965 / 84.876 ms，15.786 µs；亚皮秒步 29，最小 88 fs。本机与 Windows 逐项相同 |
| EN | E 版 1.71 ms 中止（Windows）；本机通过：片选 2105.769 µs，校验 2149.374 µs，锁定 80.682 ms，1.71 ms 处最小步长 1.88 fs | Windows：2105.748 µs，2149.348 µs，80.682 ms；亚皮秒步 32，1.71 ms 处最小步长 977 fs。比工艺电容早 21.4 / 26.1 ns |

**平台一致性**：工艺电容下本机与 Windows 偶有可见差别（E 版 Drive 首次上电 28 ns，`IcRampD` 的 go1 352 ns）。固定电容下 RetryE、DLow 两平台相差 ≤4.5 ns。

**小结**：固定电容只去掉了不到 0.03% 的电压系数，所有判据结论与工艺电容一致；时序差 20–27 ns（约 5×10⁻⁵），与理论值吻合；锁定差 ≤8 µs（约 10⁻⁴），相位和加热关断不变。数值上亚皮秒步减少约 4–14 倍，最小步长大 4–10 倍，两平台结果更一致。

### 8.7 核心电源 RC 滤波（2026-12-23）

**结论**：在芯片 VDD 前串电阻、对地并电容，标称 τ = RC ≈ 22 µs（4.7 Ω + 4.7 µF 或 2.2 Ω + 10 µF），误复位和掉电时 GO 撤销偏晚都不再出现，真欠压照常复位和恢复。计入容差和直流偏压后，实际 τ 要保证在 10 µs 以上。芯片内部电路不用改。

**依据的级别**：整机图 `BiasIC_DWideRC`（TT、70 ℃，2.2 Ω / 10 µF）在 Windows 上正式通过；工艺角、失配和 τ 取值扫描是本机小测试图的结果，Windows 上没有跑过。

**做法**：`sim\MZM_RevE\rc_local.py` 原样读取归档的扫描网表（监测器 + 计时器 + GO 负载），只插入 E 版重读逻辑和 RC，并用 22.5 kΩ 代表整机其余约 80 µA 的耗电。归档不改动。

| 测试 | D 版 | E 版 | E 版 + 4.7 Ω / 4.7 µF |
|---|---|---|---|
| 1.89 → 1.782 V，100 ns，不误复位（15 角点） | 0/15 | 0/15 | 15/15 |
| 同上，200 ns（15 角点） | 4/15 | 4/15 | 15/15 |
| 同上，100 ns，带失配（39 个样本） | 1/39 | 1/39 | 39/39 |
| 1.818 → 1.782 V，100 ns，带失配（39 个样本） | 39/39 | 39/39 | 39/39 |
| 1.71 V 真欠压能复位并恢复（54 组） | 54/54 | 54/54 | 54/54 |
| 1.782 V → 0，5 µs，GO 及时撤销（27 组） | 16/27，最差 −24.07 ns | 16/27，最差 −24.46 ns | 27/27，最差 +498 ns |
| 上游 100 ns 内短路到 0（27 组） | 未测 | 未测 | 27/27，最差 +296 ns |

“及时”指芯片侧 VDD 降到 1.70 V 之前，GO 已低于当时 VDD 的 30%。掉电时 E 版撤销 GO 比 D 版晚 0.26–0.39 ns，及时的组数不变。

**取值扫描**（E 版，R × C；“最差”取全部掉电样本）：

| R × C | τ | 108 mV 回落不误复位 | 5 µs 掉电及时 | 上游短路及时 | 上游起跌到 GO 撤销，最长 |
|---|---|---|---|---|---|
| 2.2 Ω × 0.22 µF | 0.48 µs | 54/54 | 27/27，最差 +32 ns | 0/27 | 0.59 µs |
| 2.2 Ω × 0.47 µF | 1.03 µs | 54/54 | 27/27，最差 +74 ns | 0/27 | 0.79 µs |
| 2.2 Ω × 1 µF | 2.2 µs | 54/54 | 27/27，最差 +126 ns | 0/27 | 1.08 µs |
| 2.2 Ω × 2.2 µF | 4.8 µs | 54/54 | 27/27，最差 +198 ns | 16/27，最差 −24 ns | 1.54 µs |
| 2.2 Ω × 4.7 µF | 10.3 µs | 未测 | 27/27，最差 +329 ns | 27/27，最差 +91 ns | 1.93 µs（只含 27 组掉电样本） |
| 4.7 Ω × 4.7 µF | 22.1 µs | 54/54 | 27/27，最差 +443 ns | 27/27，最差 +296 ns | 3.15 µs |
| 2.2 Ω × 22 µF | 48.4 µs | 54/54 | 27/27，最差 +675 ns | 27/27，最差 +668 ns | 4.61 µs |

只治误复位，0.48 µs 就够；τ 的下限由上游短路决定，在 4.8 与 10.3 µs 之间。

**代价与限制**
- 芯片电源跟着上游变慢：从上游起跌到撤销 GO，最长由 0.28 µs 变成 3.15 µs。
- 上电等待多约 33–116 µs，电阻压降约 1 mV，均可忽略。
- RC 只接芯片 VDD，EEPROM 和片选上拉接在电阻上游。这样上游短路时，EEPROM 会先断电，芯片侧 VDD 则按 22 µs 慢慢放完。`BiasIC_DWideRC` 中片选最多比 EEPROM 电源高 1.75 V，高出 0.3 V 以上持续约 28 µs；SCK、SI、SO 不会高出。模型里没有 ESD 管，实际倒灌没有仿真，建议片选串约 1 kΩ 限流，按箝位 0.6 V 估算，灌入电流不超过约 1.2 mA。
- 串 1 kΩ 对读码的影响，按 Windows 波形和 15 pF 负载估算：边沿慢约 18 ns，SO 建立余量 493 ns，片选建立时间 260 ns（要求 80 ns）；上拉放在 EEPROM 侧时，片选低电平约 0.16 V（要求低于 0.53 V）。余量足够，没有另做仿真。
- 以上是本机小测试图的结果，Windows 上没有跑过。D 版 81 组掉电提前量与归档逐个相同。失配样本要与归档一致，须把 ngspice 播种用的 `rand()` 换成 Windows 的算法（`~/opt/msrand`），否则 `setseed` 相同也会抽到另一组样本。

**整机闭环确认**（E 版 `DWide`，1.89 → 1.782 V / 100 ns 回落，225 ms；`~/opt/runs/DWide_E_rc`）：

| 读数 | 不加 RC | 加 2.2 Ω / 10 µF | 对照：`WWide`，不加 RC |
|---|---|---|---|
| 回落时 GO 中断 | 1 次，重新读码 | 0 次 | 0 次 |
| 读码次数 | 2 | 1 | 1 |
| 首次锁定 | 86.248 ms | 86.325 ms | 86.248 ms |
| 回落后最大相位偏差 | 90.0°，86.154 ms 后重锁 | 0.342° | 0.345° |
| 末段相位偏差 | −0.191° | −0.188° | −0.188° |

- 首次锁定晚 0.077 ms，主要是芯片 VDD 上升变慢，pgd 晚了约 62 µs（这次仿真上电段没有加密网格，时刻误差约 0.4 µs）。读码时芯片 VDD 为 1.7814 V，比上游低 0.6 mV，帧内波动 0.36 mV。
- 这张图里 EEPROM 与芯片共用电阻下游的 vdd，与上面建议的接法不同。
- `rerun_d.py` 的 `DWide`/`WWide` 判据要求 VDD 等于理想源（±2 µV），会拒绝加了 RC 的结果。核对改用 `sim\MZM_RevE\rc_judge.py`，其余检查项相同，全部通过。

**正式图 `BiasIC_DWideRC`**（2026-12-23，`make_e.py` 从 D 版 `BiasIC_DWide` 生成，判据为 `check_e.py` 的 `droop_rc`）

- 接法：板级 1.8 V 为 `vsup`，经 `Rfilt` 2.2 Ω 到芯片 `vdd`，`Cfilt` 10 µF 对地；EEPROM 与片选上拉接 `vsup`。其余连线与 `BiasIC_DWide` 相同（离线连线核对）。
- 激励：与 `BiasIC_DWide` 相同的 108 mV 回落（110 ms），另加 135 ms 上游 100 ns 短路到地；136 ms 结束。
- 判据：激励和实测 τ 正确；短路前只读一次码，读帧、数据沿、引脚时序用 D 版 `DWide` 的脚本核对；`pgd`、`go`、`valid` 无中断；回落后相位偏差 <1°；短路后 GO 在芯片 VDD 降到 1.70 V 前撤销，加热关断且不重开。11 种改坏的数据都能拦下。
- 上电段的网格不能删：VDD 末段爬升很慢，不加密时求解器一步跨 3 µs，pgd 时刻会差 0.4–2.5 µs，两种电容相差 2.1 µs。从 80 µs 起用 100 ns 网格后收敛到 4 ns 以内，两种电容的校验时刻相差 26 ns，与 8.6 一致。

Windows 上（cmd）：

```bat
cd /d C:\Users\__WINUSER__\Desktop\Projects\MZM_ABC_RevE_Claude\sim\MZM_RevE && C:\Python39\python.exe -X utf8 -B -u rerun_e.py BiasIC_DWideRC
```

结果：Windows 工艺电容正式通过，读数见 8.3。Qucs-S 导出的网表与本机所用网表逐行相同；工艺电容最小步长 128 fs，没有报步长过小。导出的图面已检查，文字没有重叠。工作区数据集为工艺电容版。

## 9. 版本管理与备份（2026-12-23）

本目录是 git 仓库，主分支 `main`，收录图纸、脚本和文档。GitHub 上的公开备份是 <https://github.com/wishlessable/MZM_ABC_RevE>，本地提交后运行 `git push` 即可更新，推上去的内容任何人都能看到。

- **不入库**（见 `.gitignore`）：工艺库（`tsmc18.zip`、`cmn018*`）、复跑目录 `CandidateD\reruns`、数据集、波形和日志。这些只在本机。数据集可以在 Windows 上重跑得到，但 8.3 引用的历次正式波形没有备份。
- **工艺参数不写进入库文件**：脚本运行时从本机工艺库读，说明里只写参数名。
- **用户名**：图纸和脚本里的路径含 Windows 用户名。git 入库时自动换成占位符，检出时换回，工作区里的文件不变。规则只写在本机的 `.git\config`，由 `setup_repo.py` 设置。
- **逐字节保存**：`.gitattributes` 关闭了换行转换，检出后自检清单和 8.1 的指纹仍然有效。部分文件含路径，所以前提是用户名相同。
- **恢复**：在 `C:\Users\<用户名>\Desktop\Projects` 下运行下面三条，再按第 2 节放好仿真软件和工艺模型。文件夹名必须是 `MZM_ABC_RevE_Claude`（与 GitHub 上的仓库名不同），图纸里的器件库路径才对得上。

```bat
git clone https://github.com/wishlessable/MZM_ABC_RevE.git MZM_ABC_RevE_Claude
cd MZM_ABC_RevE_Claude
C:\Python39\python.exe -X utf8 -B setup_repo.py
```
