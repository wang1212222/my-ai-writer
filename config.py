# ============================================
# 写作助手 - 配置文件
# ============================================

import os

# DeepSeek API 配置
# 方式一（推荐）：设置环境变量 DEEPSEEK_API_KEY
#   Windows: set DEEPSEEK_API_KEY=sk-xxxx
#   Mac/Linux: export DEEPSEEK_API_KEY=sk-xxxx
# 方式二：直接修改下方字符串（注意不要提交到 GitHub！）
# 获取地址：https://platform.deepseek.com/api_keys
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")

# API 地址（一般不需要修改）
BASE_URL = "https://api.deepseek.com"

# 使用的模型
MODEL = "deepseek-chat"

# ============================================
# 写作参数
# ============================================

# 每章目标字数（中文字符）
CHAPTER_TARGET_CHARS = 2500

# 每章最少字数（少于此字数会触发续写）
CHAPTER_MIN_CHARS = 1500

# 单次API最大输出token数
MAX_TOKENS = 4096

# 创意度（0-2，越高越有创意）
TEMPERATURE = 0.8

# 最多续写轮数（防止无限循环）
MAX_CONTINUATION_ROUNDS = 4

# ============================================
# 文件路径
# ============================================

SAMPLES_DIR = "samples"
STYLE_PROMPT_FILE = "style_prompt.txt"
STORY_BIBLE_FILE = "story_bible.txt"
