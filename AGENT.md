# SmartReim - AI 助手工程说明

## 项目概览

SmartReim 是一个面向高德打车报销场景的自动化工具，核心能力是从 PDF 发票、PDF 行程单和支付截图中提取金额与时间信息，完成三方数据自动匹配。

**关键术语**：
- **Invoice（发票）**：高德打车电子发票 PDF，包含总金额字段
- **Ltinerary（行程单）**：高德打车电子行程单 PDF，包含总金额、每个行程的金额列表、交易时间
- **Payment（支付凭证）**：支付宝支付截图 JPG，通过 OCR 识别金额和交易时间

## 文件清单

| 文件 | 作用 | 是否需要修改 |
|------|------|-------------|
| `main.py` | 主流程编排，定义处理管线 | 常见修改点 |
| `extract.py` | 数据提取、数据模型定义、OCR 逻辑 | 常见修改点 |
| `invoice/*.pdf` | 输入：高德打车电子发票 | 替换为实际数据 |
| `ltinerary/*.pdf` | 输入：高德打车电子行程单 | 替换为实际数据 |
| `payment/*.jpg` | 输入：支付宝支付截图 | 替换为实际数据 |
| `result/error/` | 输出：OCR 识别失败的文件 | 自动生成 |
| `result/mismatch/` | 输出：未匹配的支付凭证 | 自动生成 |

## 核心数据模型

定义在 `extract.py` 中：

### Invoice
```python
class Invoice:
    sum: str    # 发票总金额（纯数字字符串，已去除小数点，如 "15955" 表示 159.55元）
    path: str   # PDF 文件路径
```

### Ltinerary
```python
class Ltinerary:
    sum: str          # 行程单总金额（纯数字字符串）
    value_list: list  # 每个行程单独金额列表（纯数字字符串列表）
    path: str         # PDF 文件路径
    time: str         # 精选时间戳（纯数字字符串，如 "202508091643"）
    state: str        # 匹配状态："match" 或 "mismatch"
    payment_path: str # 匹配到的支付截图路径，默认 "no_path"
```

### Payment
```python
class Payment:
    value: str  # 支付金额（纯数字字符串），OCR 失败时为 "error"
    path: str   # 截图文件路径
    name: str   # 文件名
    time: str   # 支付时间（纯数字字符串），初始为 0
```

## 金额格式约定

所有金额统一以 **纯数字字符串** 存储，去除小数点。例如：
- "159.55" → "15955"
- "123.60" → "12360"
- "666.45" → "66645"

时间格式为纯数字字符串，例如 `202508091643` 表示 2025-08-09 16:43。

## 主流程（main.py）

```
main()
├── process_invoices()        # 从 invoice/ 读取 PDF，提取金额
├── merge_pdfs()              # 合并所有发票为 发票.pdf
├── process_ltineraries()     # 从 ltinerary/ 读取 PDF，提取金额、时间、行程明细
├── match_invoice_ltinerary() # 按总金额匹配发票与行程单
├── merge_pdfs()              # 合并匹配的行程单为 行程单.pdf
├── create_signal_ltinerary_list() # 将行程单展开为单行程记录列表
├── process_payments()        # 从 payment/ 读取截图，OCR 识别金额
├── handle_error_payments()   # 筛选 OCR 失败项到 result/error/
├── match_payments_by_amount() # 按金额精确匹配行程与支付
├── match_payments_by_time()  # 按时间+金额近似匹配
├── handle_mismatch_payments()# 未匹配支付凭证到 result/mismatch/
└── create_payment_report()   # 生成 付款记录.docx
```

## 核心提取逻辑（extract.py）

### PDF 文本提取

```python
extract_text(pdf_path)  # 使用 pdfplumber 逐页提取文本
```

### 行程单解析

```python
extract_ltinerary(pdf_path)
```
- 遍历每行文本
- 包含"合计"的行 → 提取总金额 sum
- 包含"元"的行 → 提取行程金额 value 和时间 time
- 时间提取逻辑：先找"-"获取日期，再找":"获取时间，拼接为纯数字字符串

### 支付截图 OCR

**金额提取（`extract_payvalue`）**：
1. 裁剪图像：水平裁剪中间 1/3 区域，垂直裁剪上半部分
2. OCR 识别：使用 `pytesseract`，语言 `chi_sim`
3. 文本处理：取"成"字之前的内容，从后往前找包含小数点的行
4. 返回纯数字金额字符串

**时间提取（`extract_paytime`）**：
1. 裁剪图像：垂直裁剪中间 1/3 区域，水平裁剪左侧 2/3
2. OCR 识别后找包含"-"和":"的行
3. 提取纯数字时间字符串，去掉末尾 2 位

### Tesseract 配置

```python
pytesseract.pytesseract.tesseract_cmd = r'D:\Tools\tessetact\Tesseract-OCR\tesseract.exe'
```
路径在 `extract.py` 第 7 行硬编码，更换环境时需修改。

## 匹配逻辑详解

### 第一轮：金额精确匹配（match_payments_by_amount）
```
遍历 single_ltinerary_list:
  遍历 payment_list:
    若 ltinerary.value_list == payment.value
      → 标记 match，记录 payment_path，从 payment_list 移除
```

### 第二轮：时间+金额近似匹配（match_payments_by_time）
```
对 payment_list 中每个 payment 调用 extract_paytime 提取时间
遍历 single_ltinerary_list（仅 state == "mismatch" 且 time 不为空）:
  遍历 payment_list:
    若 |payment.time - ltinerary.time| < 20000 且
       |payment.value - ltinerary.value_list| < 500
      → 标记 match，记录 payment_path，从 payment_list 移除
```

时间差值单位：纯数字时间字符串直接做整数减法，20000 约对应 2 秒的数值差。
金额差值单位：分（如 500 = 5.00 元）。

## 输出说明

| 文件 | 生成位置 | 内容 |
|------|---------|------|
| `发票.pdf` | 项目根目录 | 所有 invoice/*.pdf 按原始顺序合并 |
| `行程单.pdf` | 项目根目录 | 匹配到发票的行程单合并 |
| `付款记录.docx` | 项目根目录 | 匹配到的支付截图按行程顺序排列；未匹配的显示文件路径和金额 |
| `result/error/` | 项目根目录 | OCR 识别失败的支付截图原文件 |
| `result/mismatch/` | 项目根目录 | 未匹配到任何行程的支付截图原文件 |

## 常见修改场景

### 1. 适配不同格式的发票/行程单
修改 `extract.py` 中的 `extract_text` 和 `extract_ltinerary` 函数，调整文本分割逻辑。

### 2. 调整匹配阈值
修改 `match_payments_by_time` 中的时间阈值（20000）和金额阈值（500）。

### 3. 更换 Tesseract 路径
修改 `extract.py` 第 7 行的路径配置。

### 4. 适配其他支付平台
修改 `extract_payvalue` 和 `extract_paytime` 中的图像裁剪区域和 OCR 文本解析逻辑。

## 错误排查指南

| 现象 | 可能原因 | 检查点 |
|------|---------|--------|
| `ModuleNotFoundError` | 缺少依赖包 | `pip list` 检查 pdfplumber 等是否安装 |
| TesseractNotFoundError | Tesseract 路径配置错误 | `extract.py` 第 7 行路径是否正确 |
| 支付金额提取为 "error" | OCR 识别失败 | 检查 `result/error/` 中是否有文件 |
| 行程单/发票金额提取为空 | PDF 格式不兼容 | 检查 PDF 是否能正常用 pdfplumber 读取 |
| 匹配率低 | 金额格式或时间格式不匹配 | 对比原始数据和提取后的数字字符串 |
