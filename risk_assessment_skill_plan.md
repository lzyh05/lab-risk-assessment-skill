# Skill: Lab Risk Assessment (RA) Generator

## 1. 目标

用户上传一份叙述性(narrative)的 lab procedure PDF,skill 自动：
1. 识别所有涉及的化学品及用量
2. 计算 mmol / equivalence
3. 检索每个化学品的 GHS hazard 信息(H-code)
4. 按 Imperial College Chemistry 系 RA 表格式输出为 Excel
5. 对高风险化学品自动生成 additional control measures 说明

**重要定位**:输出是**草稿**,供实验人员本人核对后重新手填,不追求 100% 免检自动化,但要尽量准确、尽量帮用户省时间。任何抓不到/不确定的数据都要如实标注,不能编造。

---

## 2. 输入

- 电子版、叙述性段落的 lab procedure PDF(不是结构化表格)
- 化学品用量通常混在段落描述中,不是标准的 "reagent: mass, mmol, equiv" 格式
- Procedure 中可能包含以下几种用量表达方式(见下方提取规则)

---

## 3. 化学品识别与分类规则

### 3.1 需要进表的化学品范围
**procedure 中所有明确提及、有具体用量(mass/volume/concentration/mmol)的物质都要进表**,包括:
- 反应物(reagents)
- 催化剂 / 酸碱助剂(**不再豁免,全部按常规试剂计算 mmol/equiv** —— 这条覆盖早期讨论中"catalyst 不计算"的假设)
- 反应生成的产物(products,按 limiting reagent 理论计量计算 mmol,equiv 通常为 1.0 或整数倍)
- 副产物(如乙酸酐乙酰化反应里生成的乙酸)
- Workup / 后处理试剂(萃取剂、洗涤液、干燥剂、结晶溶剂等)—— **进表,但 mmol/equivalence 栏留空**(不计算)

### 3.2 判断"是否参与 equivalence 计算"的标准
唯一的判断标准是**用途**,不是"是不是催化剂":
- 参与反应计量关系的物质(反应物、催化剂、酸碱助剂、产物、副产物)→ 计算 mmol + equiv
- 纯粹作为**溶剂/萃取/洗涤/干燥/重结晶**用途的物质 → 不计算 equiv,但仍进表

### 3.3 Limiting reagent(equivalence 基准)
- 基准 = procedure 涉及的所有 reagent/product 中,**mmol 数值最小**的那个,记为 1.0 equiv
- 其余试剂 equiv = 自身 mmol / 基准 mmol
- **特殊情况:"XS"(excess)标记** —— 当 procedure 明确将某试剂描述为"过量投加"、"加到反应完全/直到...为止"、或只给出一个大致范围/目标量而非精确投料量时(例如 "generate chlorine gas (80–100 mmol)" 这种表述,该气体是通过另外两种试剂原位生成、直到反应完成为止),equivalence 栏填 **"XS"** 而不是计算出的数字。mmol 栏仍然填一个代表性数值(如范围中值或 procedure 给出的目标值)。
  - 触发条件:procedure 原文使用"excess"、"until complete"等措辞,或该试剂本身是通过持续/原位生成而非一次性精确称量得到的
  - 边界情况需要 LLM 谨慎判断,如遇到无法确定是否为 XS 的情况,优先按可计算数值处理并在旁注标注,让人工复核

---

## 4. 用量提取与单位换算规则

Procedure 里试剂用量可能以以下几种形式出现,提取时需要分支处理:

| 描述形式 | 处理方式 | 示例 |
|---|---|---|
| 直接给出质量(mass) | 直接用,mass ÷ FW × 1000 = mmol | "ferrocene (0.100 g)" |
| 直接给出体积(volume)+ 已知密度 | volume × density = mass,再算 mmol | "acetic anhydride (0.5 mL)" |
| 直接给出 mmol | 直接用,反推 mass = mmol/1000 × FW(如需要) | "ferrocene (0.538 mmol)" |
| 摩尔浓度 × 体积(如 "3M aq. NaOH (4 mL)") | mmol = 浓度(mol/L) × 体积(L) × 1000,**不走 mass/FW 路径** | "3 M aq. NaOH (4 mL)" → 12.0 mmol |
| 以"滴数"(drops)给出 | **1 drop ≈ 0.5 mL**,换算后的体积前加 "ca." 前缀标注为估算值 | "85% phosphoric acid (3 drops)" → ca. 1.5 mL(注:早期讨论中一度以为是 3 mL,已通过样例核实原文提取有误,不采纳该错误示例) |
| 气体,只给出 mmol(无体积) | 用理想气体方程 PV=nRT(常温 25°C、1 atm)反推体积,填入 Vol. 栏,可以给一个合理范围 | "chlorine gas (80–100 mmol)" → Vol. ≈ 2–2.5 L |
| 水合物形式(如 "iron(II) chloride tetrahydrate") | **必须按水合物分子式查找/计算 FW**,不能默认无水形式。提取时需注意 procedure 或 hazard 附表中是否提到 "anhydrous"/"hydrate"/"tetrahydrate" 等字样 | FeCl₂·4H₂O → FW = 198.81(不是无水 FeCl₂ 的 126.75) |

**计算精度规则**:mmol/equivalence 的运算过程**使用未经四舍五入的原始 FW 精确值**,只有最终显示在 FW 栏的数值四舍五入到 2 位小数。

---

## 5. Significant Figures / 显示精度规则

| 栏位 | 精度规则 |
|---|---|
| Formula Weight (FW) | 统一 **2 位小数**(显示层面四舍五入,计算层面用原始精度) |
| Density (Dens.) | 沿用数据源给出的精度,不强制统一(通常 2-3 位小数) |
| Volume (Vol.) | **3 位有效数字** |
| Mass | **3 位有效数字**;若为 "ca." 估算值,允许降到 2 位有效数字 |
| mmol | **3 位有效数字** |
| Equivalence | **1 位小数**;过量试剂填 "XS" |

---

## 6. SDS / Hazard 数据检索策略

### 6.1 数据源优先级
1. **PubChem PUG REST / PUG View API**(优先,免费、结构化 JSON,含 GHS classification,来源包含供应商 SDS)
2. **Sigma-Aldrich** 官网 SDS 页面(网页抓取,作为交叉验证/补充)
3. **Carl Roth** 官网 SDS 页面(同上)
4. 若三者都无结果 → 如实标注 **"SDS not found - manual verification required"**,不得编造 H-code

### 6.2 多源合并规则
- 同一 H-code 若在多个数据源中都出现 → **取并集**记录
- 在同一格子内标注**来源与出现次数**,格式:`H314 (Sigma×1, Roth×1)`
- 若来源间 H-code 有出入(比如某源多列出一个),仍然取并集,不做取舍判断,交由人工核实

---

## 7. Hazard 表格填写规则(核心逻辑)

### 7.1 表格结构(11 个 hazard 大类,固定不变,来自截图)
1. Not hazardous — **打勾 ✓**
2. Is Exposure Limit ≤50ppm — **打勾 ✓**
3. Fatal and Highly Toxic — **1/2/3/A 编号**
4. Toxic / Harmful — **1/2/3/A 编号**
5. Carcinogen / Teratogen / Mutagen — **1/2/3/A 编号**
6. Corrosive / Irritant / Sensitiser — **1/2/3/A 编号**
7. Highly Flammable / Flammable — **打勾 ✓**
8. Pyrophoric or Water/Air-reactive — **打勾 ✓**
9. Oxidising — **打勾 ✓**
10. Lachrymator / Stench — **打勾 ✓**
11. Environmental Hazard — **打勾 ✓**
12. Other(e.g. explosive)— 文字备注

### 7.2 编号规则(适用于第 3/4/5/6 栏)
- 1 = oral, 2 = skin & eyes, 3 = inhalation
- 若同一试剂通过多种途径有害 → **用英文逗号分隔**,如 "1,2,3"(**严禁**写成无分隔符的 "123")
- 若是新化合物、无实验暴露途径数据 → 填 "A"(assume hazardous via all routes)

### 7.3 Other 栏规则
- **只记录前面 11 个栏位都未覆盖到的新 H-code**,严禁重复记录已经在专用栏归类过的内容
- 格式:`H336: May cause drowsiness or dizziness`(H-code + 简短官方描述)

### 7.4 Additional Control Measures(高风险试剂自动触发)
若某化学品命中以下任一 H-code:**H300, H310, H330, H220, H222, H250, H270, H271, H317**
→ 自动生成一段补充说明,格式仿照:
```
[化学品名]: [触发的 H-code], [简短含义说明]. [建议的操作管控措施,如"放置于通风橱内操作,避免长时间开放暴露"]
```
建议放在主表格下方或单独一个 sheet("Additional Controls"),需要在实现时和用户最终确认排版位置。

---

## 8. 输出格式

**Excel 文件**,主表列(严格按此顺序):

`Chemical | FW | Dens. | Vol. | Mass | mmol | Equiv | Not hazardous | Is Exposure Limit≤50ppm | Fatal/Highly Toxic | Toxic/Harmful | Carcinogen/Teratogen/Mutagen | Corrosive/Irritant/Sensitiser | Highly Flammable | Pyrophoric/Water-reactive | Oxidising | Lachrymator/Stench | Environmental Hazard | Other`

- 化学品按 procedure 中出现顺序编号(如 "(1) Ferrocene"),与反应 scheme 编号对应
- 表格顶部或旁注注明:本表为 AI 生成草稿,仅供参考,须由实验人员本人核实后重新确认填写
- Additional Control Measures 建议单独一个 sheet 或紧跟主表下方(具体排版可在实现阶段与用户敲定)

---

## 9. 已知边界情况 / 易错点(供实现时写成 few-shot 或规则说明)

- Catalyst/助剂**不再豁免**计算,早期讨论一度以为要豁免,已被用户提供的真实历史数据(85% H₃PO₄ 案例)推翻
- Workup 试剂进表但 equiv 留空,不是完全排除在表外
- 摩尔浓度试剂(如 "3M NaOH")按浓度×体积算,不走 mass/FW
- 滴数按 1 drop ≈ 0.5 mL 估算,加 "ca." 前缀
- 气体只给 mmol 时用理想气体定律反推体积
- 水合物形式需要按水合物分子式查 FW,不能默认无水形式
- "XS" 是 equivalence 栏的合法值,用于表示过量/原位生成/无法精确计量的试剂
- 历史 RA 样例中存在一些明显的人为笔误(如 "123" 应为 "1,2,3"；FW 写成 "18" 应为 "186.05"),skill 生成时应遵循规则本身的逻辑,不应模仿这些错误

---

## 10. 建议的技术实现方式(供 Claude Code 参考)

1. **PDF 读取**:提取 procedure 全文文本(叙述段落),交给 LLM 做化学品/用量的结构化抽取(建议输出中间 JSON:chemical name, raw quantity description, quantity type[mass/volume/mmol/concentration/drops/gas], role[reagent/catalyst/product/workup])
2. **FW/Density 查询**:优先 PubChem PUG REST(通过化合物名或 CAS 查 CID,再查 MolecularWeight),必要时向用户確認水合物形式
3. **Mole/equivalence 计算**:按第 4、5 节规则用 Python 脚本处理(避免 LLM 直接算数出错),先算原始精度,最后再格式化四舍五入
4. **SDS/H-code 检索**:PubChem PUG View 的 GHS Classification 部分优先;若需要,web_fetch Sigma-Aldrich / Carl Roth 对应产品 SDS 页面做补充,合并去重并标注来源次数
5. **Hazard 表格映射**:维护一份「H-code → 所属大类」的映射表(基于截图那张对照表),供程序判断某个 H-code 该填进哪一栏、以及该栏是打勾还是填编号
6. **Additional Controls 检测**:维护高风险 H-code 列表(H300/H310/H330/H220/H222/H250/H270/H271/H317),命中后调用 LLM 生成建议文字
7. **Excel 生成**:用 openpyxl 按第 8 节格式输出,建议保留原表格的视觉风格(表头深色底+白字,数据区浅黄底)以便用户熟悉

---

## 11. 尚待用户确认/后续可迭代的事项

- Additional Controls 具体排版位置(主表下方 vs 独立 sheet)
- 是否需要在 SDS 查不到时,尝试用相似结构化合物做保守估计(目前规则是**不这样做**,如实报告)
- H-code → hazard 大类映射表需要完整整理(目前只有截图里的部分示例,需要补全所有常见 H-code 的归类)
