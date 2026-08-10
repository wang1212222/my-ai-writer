# ============================================
# 写作助手 - 风格分析工具
# 运行此脚本，分析 samples/ 中的范文，生成风格画像
# ============================================

import os
import sys

try:
    from docx import Document
except ImportError:
    print("请先安装 python-docx：pip install python-docx")
    sys.exit(1)

try:
    from openai import OpenAI
except ImportError:
    print("请先安装 openai：pip install openai")
    sys.exit(1)

import config

# ------------------------------------------------------------
def read_docx(filepath):
    """读取 .docx 文件，返回纯文本内容"""
    doc = Document(filepath)
    paragraphs = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def collect_samples(samples_dir):
    """遍历 samples 文件夹，读取所有 .docx 文件"""
    all_texts = []
    files = sorted([
        f for f in os.listdir(samples_dir) if f.endswith(".docx")
    ])
    
    if not files:
        print(f"错误：在 {samples_dir}/ 中没有找到 .docx 文件！")
        sys.exit(1)
    
    print(f"找到 {len(files)} 个范文文件：")
    for f in files:
        path = os.path.join(samples_dir, f)
        try:
            text = read_docx(path)
            word_count = len(text)
            all_texts.append((f, text))
            print(f"  ✓ {f} （{word_count} 字符）")
        except Exception as e:
            print(f"  ✗ {f} 读取失败：{e}")
    
    return all_texts


def build_style_analysis_prompt(samples):
    """构建发送给 AI 的风格分析 prompt"""
    combined_text = ""
    for filename, text in samples:
        combined_text += f"\n\n=== 范文：《{filename}》 ===\n{text[:3000]}"  # 每篇取前3000字
    
    prompt = f"""你是一位专业的文学分析专家。请仔细阅读以下我写的范文，然后帮我提炼出一份详细的"写作风格画像"。这份风格画像将用于指导AI模仿我的风格进行小说创作。

{combined_text}

请从以下几个维度分析我的写作风格，给出尽量具体、可操作的描述：

1. **语言特点**：用词习惯、句式偏好（长短句）、修辞手法使用频率、口语化还是书面化
2. **叙事视角**：第一人称/第三人称、全知视角还是限知视角
3. **节奏控制**：快节奏还是慢节奏、详略分配习惯、场景切换方式
4. **情感表达**：直白还是含蓄、心理描写深度、情感渲染方式
5. **对话风格**：对话比例、对话标签的使用习惯、角色语言区分度
6. **描写偏好**：环境描写、外貌描写、动作描写的比重和风格
7. **段落结构**：段落长度、分段逻辑、章节组织方式
8. **独特印记**：任何你觉得独属于我的写作特点、口头禅式表达、惯用意象

请直接输出风格画像内容，不要加"好的"之类的开头语。语言要精炼、具体、可操作。输出2000字以内。"""
    
    return prompt


def main():
    print("=" * 50)
    print("  写作助手 - 风格分析工具")
    print("=" * 50)
    
    # 检查 API Key
    if config.API_KEY == "your-api-key-here" or not config.API_KEY:
        print("\n错误：请先配置 DeepSeek API Key！")
        print("方式一：设置环境变量 DEEPSEEK_API_KEY")
        print("方式二：在 config.py 中修改 API_KEY")
        print("获取地址：https://platform.deepseek.com/api_keys")
        sys.exit(1)
    
    # 收集范文
    samples_dir = os.path.join(os.path.dirname(__file__), config.SAMPLES_DIR)
    samples = collect_samples(samples_dir)
    print(f"\n共收集到 {len(samples)} 篇范文，开始分析……\n")
    
    # 构建 prompt
    prompt = build_style_analysis_prompt(samples)
    
    # 调用 DeepSeek API
    print("正在调用 DeepSeek API 进行风格分析（约需 30-60 秒）……")
    try:
        client = OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)
        response = client.chat.completions.create(
            model=config.MODEL,
            messages=[
                {"role": "system", "content": "你是一位专业的文学风格分析专家。"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=3000,
            temperature=0.3,  # 分析任务用低温度更准确
        )
        
        style_prompt = response.choices[0].message.content.strip()
        
    except Exception as e:
        print(f"\nAPI 调用失败：{e}")
        sys.exit(1)
    
    # 保存风格画像
    output_path = os.path.join(os.path.dirname(__file__), config.STYLE_PROMPT_FILE)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(style_prompt)
    
    print(f"\n✓ 风格画像已保存到：{output_path}")
    print(f"  共 {len(style_prompt)} 字符")
    print("\n" + "=" * 50)
    print("  风格分析完成！现在可以运行 novel_writer.py 开始写作")
    print("=" * 50)


if __name__ == "__main__":
    main()
