# SmartReim - 智能报销处理系统

## 简介

SmartReim 是一个自动化报销处理工具，能够从 **高德打车** 的电子发票（PDF）、电子行程单（PDF）和支付宝支付截图（JPG）中提取关键信息，自动完成金额匹配、文件合并和报表生成，大幅减少人工对账的工作量。

## 功能

- **发票处理**：从高德打车电子发票 PDF 中提取金额信息，合并所有发票为一个 PDF 文件
- **行程单处理**：从电子行程单 PDF 中提取总金额、行程金额列表和时间信息
- **支付凭证处理**：通过 OCR 识别支付宝支付截图中的金额和时间
- **自动匹配**：
  - 按总金额匹配发票与行程单
  - 按精确金额匹配行程单与支付凭证
  - 按时间（误差 < 20 秒）和金额（误差 < 5 元）近似匹配未匹配项
- **报表生成**：将匹配的支付凭证图片按行程顺序组合为 Word 文档
- **异常处理**：
  - OCR 识别失败的支付截图保存至 `result/error/`
  - 未匹配的支付截图保存至 `result/mismatch/`

## 项目结构

```
SmartReim/
├── invoice/                    # 高德打车电子发票 PDF（输入）
├── ltinerary/                  # 高德打车电子行程单 PDF（输入）
├── payment/                    # 支付宝支付截图 JPG（输入）
├── result/
│   ├── error/                  # OCR 识别失败的截图
│   └── mismatch/               # 未匹配的截图
├── extract.py                  # 核心提取模块（PDF文本提取、OCR识别、数据模型）
├── main.py                     # 主程序入口
├── README.md                   # 本文件
├── AGENT.md                    # AI 助手工程说明文件
├── 发票.pdf                     # 输出：合并后的发票 PDF
├── 行程单.pdf                   # 输出：合并后的行程单 PDF
└── 付款记录.docx                # 输出：付款凭证报告 Word 文档
```

## 环境要求

- Python 3.10+
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki)（需安装中文语言包 `chi_sim`）
- 依赖包（见下方安装步骤）

## 安装与配置

### 1. 安装 Python 依赖

推荐使用 conda 虚拟环境：

```bash
conda create -n py_smartreim python=3.10
conda activate py_smartreim
pip install pdfplumber PyPDF2 python-docx pytesseract Pillow
```

### 2. 安装 Tesseract OCR

Windows 系统请从 [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki) 下载安装程序，安装时务必勾选 **简体中文语言包（chi_sim）**。

安装后，在 `extract.py` 中配置正确的 Tesseract 路径：

```python
pytesseract.pytesseract.tesseract_cmd = r'D:\Tools\tessetact\Tesseract-OCR\tesseract.exe'
```

### 3. 准备输入文件

将以下文件放入对应目录（已预置示例数据）：

| 目录 | 文件类型 | 文件命名示例 |
|------|---------|-------------|
| `invoice/` | 高德打车电子发票 PDF | `【T3出行-159.55元-5个行程】高德打车电子发票.pdf` |
| `ltinerary/` | 高德打车电子行程单 PDF | `【T3出行-159.55元-5个行程】高德打车电子行程单.pdf` |
| `payment/` | 支付宝支付截图 JPG | `Screenshot_2025-08-09-16-43-36-832_com.eg.android.AlipayGphone.jpg` |

## 使用方法

在项目根目录下运行：

```bash
python main.py
```

### 处理流程

```
invoice/ ──► 提取金额 ──► 合并发票 ──► 发票.pdf
                          │
ltinerary/ ──► 提取金额/时间 ──► 按总金额匹配发票 ──► 合并行程单 ──► 行程单.pdf
                          │
                          ├──► 展开为单行程记录
                          │
payment/ ──► OCR识别金额/时间 ──► 按金额精确匹配 ──► 按时间近似匹配 ──► 付款记录.docx
                          │
                 OCR失败 → result/error/
                 未匹配 → result/mismatch/
```

### 输出文件

| 文件 | 说明 |
|------|------|
| `发票.pdf` | 所有发票 PDF 合并为一个文件 |
| `行程单.pdf` | 已匹配发票的行程单合并为一个文件 |
| `付款记录.docx` | 行程的支付截图按顺序组合的 Word 文档 |
| `result/error/` | OCR 识别失败的支付截图 |
| `result/mismatch/` | 未匹配到对应行程的支付截图 |

## 匹配逻辑

1. **精确匹配**：比较行程单中单个行程金额与支付凭证的金额是否完全一致
2. **近似匹配**：对未匹配记录，比较时间戳差值 < 20000 且金额差值 < 500（分），满足条件则匹配成功
3. 匹配后的支付凭证会从待匹配列表中移除，确保一一对应

## 注意事项

- Tesseract OCR 的识别质量直接影响支付金额和时间的提取准确率
- 确保支付截图为支付宝账单截图格式，包含清晰的金额和交易时间
- 当前版本针对高德打车场景设计，其他场景需调整提取逻辑
