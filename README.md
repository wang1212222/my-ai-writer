# 写作助手

基于 DeepSeek API 的 AI 小说写作助手，支持风格分析、全书设定管理和章节写作。

## 功能

- **风格分析**：分析范文，自动生成写作风格画像
- **全书设定**：可视化编辑故事背景、人物设定、情节走向
- **章节写作**：多章节管理，基于前情摘要保持上下文连贯

## 安装

```bash
pip install -r requirements.txt
```

## 配置 API Key

**方式一（推荐）：环境变量**

```bash
# Windows
set DEEPSEEK_API_KEY=sk-你的key

# Mac/Linux
export DEEPSEEK_API_KEY=sk-你的key
```

**方式二：直接修改 `config.py`**

在 `config.py` 中找到 `API_KEY`，将 `"your-api-key-here"` 替换为你的 Key。

> 获取 Key：https://platform.deepseek.com/api_keys

## 使用

### 第一步：分析风格（可选）

1. 在 `samples/` 目录下放入你的范文（.docx 格式）
2. 运行风格分析：

```bash
python build_style.py
```

这会生成 `style_prompt.txt`，包含你的写作风格画像。

### 第二步：开始写作

```bash
python novel_writer.py
```

打开 GUI 界面后：
1. 在「全书设定」标签页编辑故事背景、人物设定
2. 在「章节写作」标签页新建章节，填写章节想法
3. 点击「生成本章」开始写作

## 配置说明

编辑 `config.py` 可调整：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `CHAPTER_TARGET_CHARS` | 2500 | 每章目标字数 |
| `CHAPTER_MIN_CHARS` | 1500 | 最少字数（低于此值触发续写提示） |
| `MAX_TOKENS` | 4096 | 单次 API 最大输出 token |
| `TEMPERATURE` | 0.8 | 创意度（0-2） |
| `MODEL` | deepseek-chat | 使用的模型 |

## 依赖

- Python 3.8+
- openai
- python-docx
- tkinter（Python 自带）
