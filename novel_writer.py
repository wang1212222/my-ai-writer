# ============================================
# 写作助手 - 主程序
# 多标签页 GUI，支持全书设定编辑 + 章节写作
# ============================================

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import os
import sys
import threading
from queue import Queue, Empty

# 检查依赖
try:
    from openai import OpenAI
except ImportError:
    print("请先安装 openai：pip install openai")
    sys.exit(1)

import config


class NovelWriterApp:
    """写作助手主应用"""

    def __init__(self, root):
        self.root = root
        self.root.title("写作助手")
        self.root.geometry("1200x800")
        self.root.minsize(900, 600)

        # ---- 数据状态 ----
        self.chapters = []          # [{id, idea, content, summary}, ...]
        self.chapter_summaries = [] # 已生成章节的摘要列表
        self.current_chapter_idx = -1
        self.generating = False    # 是否正在生成中
        self.queue = Queue()       # 线程通信队列

        # ---- 加载文件 ----
        self.style_prompt = self.load_style_prompt()
        self.story_bible_path = os.path.join(
            os.path.dirname(__file__), config.STORY_BIBLE_FILE
        )

        # ---- 构建界面 ----
        self.setup_ui()
        self.load_or_create_bible()

        # ---- 启动队列检查 ----
        self._check_queue()

    # ================================================================
    #  界面搭建
    # ================================================================

    def setup_ui(self):
        """搭建主界面：标签页"""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Tab 1：全书设定
        self.tab_bible = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_bible, text="  全书设定  ")
        self.setup_bible_tab()

        # Tab 2：章节写作
        self.tab_writing = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_writing, text="  章节写作  ")
        self.setup_writing_tab()

    # ---- Tab 1：全书设定 ----

    def setup_bible_tab(self):
        """搭建全书设定标签页"""
        # 说明文字
        lbl = ttk.Label(
            self.tab_bible,
            text="以下是全书的设定（铁律），将作为最高优先级注入每章的写作指令。\n"
                 "请在这里编辑你的故事背景、人物设定、情节走向等内容。",
            justify=tk.LEFT,
            font=("Microsoft YaHei UI", 10),
        )
        lbl.pack(padx=10, pady=(10, 5), anchor="w")

        # 编辑区
        edit_frame = ttk.Frame(self.tab_bible)
        edit_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.bible_text = tk.Text(
            edit_frame,
            wrap=tk.WORD,
            font=("Microsoft YaHei UI", 11),
            undo=True,
        )
        bible_scroll = ttk.Scrollbar(edit_frame, command=self.bible_text.yview)
        self.bible_text.configure(yscrollcommand=bible_scroll.set)

        self.bible_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bible_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 按钮区
        btn_frame = ttk.Frame(self.tab_bible)
        btn_frame.pack(fill=tk.X, padx=10, pady=(5, 10))

        ttk.Button(
            btn_frame, text="💾 保存设定", command=self.save_story_bible
        ).pack(side=tk.LEFT, padx=(0, 10))

        self.bible_status = ttk.Label(btn_frame, text="", foreground="green")
        self.bible_status.pack(side=tk.LEFT)

    def load_or_create_bible(self):
        """加载全书设定，不存在则用模板创建"""
        if os.path.exists(self.story_bible_path):
            with open(self.story_bible_path, "r", encoding="utf-8") as f:
                content = f.read()
        else:
            content = (
                "# 全书设定\n\n"
                "## 故事背景\n[请在此描述你的故事背景、世界观设定]\n\n"
                "## 主要人物\n[姓名、性格、外貌、关系等]\n\n"
                "## 故事主线\n[主要情节走向、核心冲突]\n\n"
                "## 特殊设定\n[魔法体系、科技设定、社会结构等]\n\n"
                "## 写作注意事项\n[你希望AI特别注意的事项]\n"
            )
            with open(self.story_bible_path, "w", encoding="utf-8") as f:
                f.write(content)

        self.bible_text.insert("1.0", content)

    def save_story_bible(self):
        """保存全书设定到文件"""
        content = self.bible_text.get("1.0", tk.END).strip()
        with open(self.story_bible_path, "w", encoding="utf-8") as f:
            f.write(content)
        self.bible_status.configure(text="✓ 已保存")
        self.root.after(2000, lambda: self.bible_status.configure(text=""))

    def get_story_bible(self):
        """获取当前全书设定内容"""
        return self.bible_text.get("1.0", tk.END).strip()

    # ---- Tab 2：章节写作 ----

    def setup_writing_tab(self):
        """搭建章节写作标签页"""
        # 使用 PanedWindow 实现左右分栏
        paned = ttk.PanedWindow(self.tab_writing, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # ---- 左侧：章节列表 ----
        left_frame = ttk.Frame(paned)
        paned.add(left_frame, weight=1)

        ttk.Label(
            left_frame, text="章节列表", font=("Microsoft YaHei UI", 10, "bold")
        ).pack(padx=5, pady=(5, 0), anchor="w")

        # 章节列表框
        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.chapter_listbox = tk.Listbox(
            list_frame,
            font=("Microsoft YaHei UI", 10),
            selectmode=tk.SINGLE,
            exportselection=False,
        )
        list_scroll = ttk.Scrollbar(list_frame, command=self.chapter_listbox.yview)
        self.chapter_listbox.configure(yscrollcommand=list_scroll.set)

        self.chapter_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        list_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.chapter_listbox.bind("<<ListboxSelect>>", self.on_chapter_select)

        # 章节操作按钮
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=(0, 10))

        ttk.Button(
            btn_frame, text="＋ 新建章节", command=self.add_chapter
        ).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(
            btn_frame, text="✕ 删除章节", command=self.delete_chapter
        ).pack(side=tk.LEFT)

        # ---- 右侧：想法输入 + 正文输出 ----
        right_frame = ttk.Frame(paned)
        paned.add(right_frame, weight=3)

        # 章节想法输入区
        ttk.Label(
            right_frame,
            text="本章想法 / 情节大纲",
            font=("Microsoft YaHei UI", 10, "bold"),
        ).pack(padx=5, pady=(5, 0), anchor="w")

        self.idea_text = scrolledtext.ScrolledText(
            right_frame,
            wrap=tk.WORD,
            font=("Microsoft YaHei UI", 10),
            height=5,
        )
        self.idea_text.pack(fill=tk.X, padx=5, pady=5)

        # 操作按钮行
        action_frame = ttk.Frame(right_frame)
        action_frame.pack(fill=tk.X, padx=5, pady=(0, 5))

        self.btn_generate = ttk.Button(
            action_frame, text="▶ 生成本章", command=self.generate_chapter
        )
        self.btn_generate.pack(side=tk.LEFT, padx=(0, 5))

        self.btn_continue = ttk.Button(
            action_frame,
            text="→ 继续生成",
            command=self.continue_chapter,
            state="disabled",
        )
        self.btn_continue.pack(side=tk.LEFT, padx=(0, 5))

        self.btn_regenerate = ttk.Button(
            action_frame,
            text="↻ 重新生成",
            command=self.regenerate_chapter,
            state="disabled",
        )
        self.btn_regenerate.pack(side=tk.LEFT, padx=(0, 5))

        self.btn_stop = ttk.Button(
            action_frame,
            text="■ 停止生成",
            command=self.stop_generation,
            state="disabled",
        )
        self.btn_stop.pack(side=tk.LEFT)

        # 状态标签
        self.gen_status = ttk.Label(action_frame, text="", foreground="blue")
        self.gen_status.pack(side=tk.RIGHT)

        # 正文显示区
        ttk.Label(
            right_frame,
            text="正文输出",
            font=("Microsoft YaHei UI", 10, "bold"),
        ).pack(padx=5, pady=(5, 0), anchor="w")

        output_frame = ttk.Frame(right_frame)
        output_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 10))

        self.output_text = tk.Text(
            output_frame,
            wrap=tk.WORD,
            font=("Microsoft YaHei UI", 11),
            spacing1=2,
            spacing2=2,
        )
        self.output_text.configure(state="disabled")
        output_scroll = ttk.Scrollbar(
            output_frame, command=self.output_text.yview
        )
        self.output_text.configure(yscrollcommand=output_scroll.set)

        self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        output_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    # ================================================================
    #  章节管理
    # ================================================================

    def add_chapter(self):
        """添加新章节"""
        # 先保存当前草稿
        self.save_current_draft()

        chapter = {
            "id": len(self.chapters) + 1,
            "idea": "",
            "content": "",
            "summary": "",
        }
        self.chapters.append(chapter)
        self.refresh_chapter_list()
        # 选中新章节
        idx = len(self.chapters) - 1
        self.chapter_listbox.selection_clear(0, tk.END)
        self.chapter_listbox.selection_set(idx)
        self.current_chapter_idx = idx
        self.clear_right_panel()

    def delete_chapter(self):
        """删除当前章节"""
        if self.current_chapter_idx < 0:
            messagebox.showwarning("提示", "请先选择一个章节")
            return

        idx = self.current_chapter_idx
        chap = self.chapters[idx]

        if chap.get("content"):
            ok = messagebox.askyesno("确认删除", "该章节已有生成内容，确认删除？")
        else:
            ok = messagebox.askyesno("确认删除", "确认删除此章节？")

        if not ok:
            return

        self.chapters.pop(idx)
        # 重新编号
        for i, c in enumerate(self.chapters):
            c["id"] = i + 1

        # 清理相关摘要
        if idx < len(self.chapter_summaries):
            self.chapter_summaries.pop(idx)

        self.current_chapter_idx = -1
        self.refresh_chapter_list()
        self.clear_right_panel()

    def refresh_chapter_list(self):
        """刷新章节列表显示"""
        self.chapter_listbox.delete(0, tk.END)
        for c in self.chapters:
            marker = " ✓" if c.get("content") else " …"
            self.chapter_listbox.insert(tk.END, f"第{c['id']}章{marker}")

    def on_chapter_select(self, event):
        """章节列表选中事件"""
        selection = self.chapter_listbox.curselection()
        if not selection:
            return

        # 保存当前章节的草稿
        self.save_current_draft()

        idx = selection[0]
        self.current_chapter_idx = idx
        chap = self.chapters[idx]

        # 加载想法
        self.idea_text.delete("1.0", tk.END)
        self.idea_text.insert("1.0", chap.get("idea", ""))

        # 加载内容
        self.clear_output()
        if chap.get("content"):
            self.append_output(chap["content"])

        # 更新按钮状态
        self.update_button_states()

    def save_current_draft(self):
        """保存当前章节的想法草稿"""
        if self.current_chapter_idx < 0:
            return
        idea = self.idea_text.get("1.0", tk.END).strip()
        self.chapters[self.current_chapter_idx]["idea"] = idea

    def clear_right_panel(self):
        """清空右侧面板"""
        self.idea_text.delete("1.0", tk.END)
        self.clear_output()
        self.update_button_states()

    # ================================================================
    #  输出区操作
    # ================================================================

    def append_output(self, text):
        """向输出区追加文本"""
        self.output_text.configure(state="normal")
        self.output_text.insert(tk.END, text)
        self.output_text.see(tk.END)
        self.output_text.configure(state="disabled")
        self.root.update_idletasks()

    def clear_output(self):
        """清空输出区"""
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", tk.END)
        self.output_text.configure(state="disabled")

    def get_output_text(self):
        """获取输出区全部文本"""
        return self.output_text.get("1.0", tk.END).strip()

    # ================================================================
    #  按钮状态管理
    # ================================================================

    def update_button_states(self):
        """根据当前状态更新按钮可用性"""
        if self.generating:
            self.btn_generate.configure(state="disabled")
            self.btn_continue.configure(state="disabled")
            self.btn_regenerate.configure(state="disabled")
            self.btn_stop.configure(state="normal")
        else:
            has_chapter = self.current_chapter_idx >= 0
            self.btn_generate.configure(state="normal" if has_chapter else "disabled")

            # 有内容时才可以继续/重新生成
            chap = self.chapters[self.current_chapter_idx] if has_chapter else {}
            has_content = bool(chap.get("content", ""))
            self.btn_continue.configure(state="normal" if has_content else "disabled")
            self.btn_regenerate.configure(state="normal" if has_content else "disabled")
            self.btn_stop.configure(state="disabled")

    def set_generating(self, generating):
        """设置生成状态"""
        self.generating = generating
        self.update_button_states()

    # ================================================================
    #  文件加载
    # ================================================================

    def load_style_prompt(self):
        """加载风格画像文件"""
        style_path = os.path.join(
            os.path.dirname(__file__), config.STYLE_PROMPT_FILE
        )
        if not os.path.exists(style_path):
            messagebox.showwarning(
                "缺少风格画像",
                "未找到 style_prompt.txt。\n\n"
                "请先运行 build_style.py 分析你的范文，生成风格画像。\n"
                "命令：python build_style.py",
            )
            return "请以专业小说家的水准进行创作。"
        with open(style_path, "r", encoding="utf-8") as f:
            return f.read().strip()

    # ================================================================
    #  Prompt 构建
    # ================================================================

    def build_system_prompt(self):
        """构建系统 prompt（风格层）"""
        return (
            "你是一位专业的小说写作助手。请严格按照以下风格要求进行创作。\n\n"
            f"【写作风格要求】\n{self.style_prompt}\n\n"
            "写作要求：\n"
            f"- 每章字数约{config.CHAPTER_TARGET_CHARS}字\n"
            "- 保持风格一致性，前后连贯\n"
            "- 注重细节描写和情感表达\n"
            "- 直接写正文内容，不需要写章节标题"
        )

    def build_chapter_prompt(self, chap_idx):
        """构建章节生成 prompt（4层架构）"""
        bible = self.get_story_bible()

        # 前情简介
        summaries_text = "（无，这是第一章）"
        if self.chapter_summaries:
            summaries_text = ""
            for i, s in enumerate(self.chapter_summaries):
                summaries_text += f"第{i+1}章摘要：{s}\n"

        chap = self.chapters[chap_idx]
        idea = self.idea_text.get("1.0", tk.END).strip()
        if not idea:
            idea = chap.get("idea", "请自由发挥")

        prompt = (
            "【铁律 - 全书设定】\n"
            f"{bible}\n\n"
            "【前情简介】\n"
            f"{summaries_text}\n"
            "【本章要求】\n"
            f"请写第{chap['id']}章：\n{idea}\n"
        )
        return prompt

    def build_continuation_prompt(self):
        """构建续写 prompt"""
        return "请从断点处继续写下去，保持风格和情节一致。"

    def build_summary_prompt(self, content):
        """构建摘要生成 prompt"""
        return (
            "请为以下章节内容写一个200字以内的精炼摘要，"
            "用于后续章节的前情回顾。只输出摘要内容，不要其他说明。\n\n"
            f"{content[:2000]}"
        )

    # ================================================================
    #  章节生成
    # ================================================================

    def generate_chapter(self):
        """生成本章"""
        if self.current_chapter_idx < 0:
            messagebox.showwarning("提示", "请先在左侧新建或选择一个章节")
            return

        if self.generating:
            return

        # 保存草稿
        self.save_current_draft()

        # 确认前情
        if self.chapter_summaries:
            ok = messagebox.askyesno(
                "确认生成",
                f"将基于前 {len(self.chapter_summaries)} 章的摘要来保持上下文连贯。\n\n继续生成吗？",
            )
            if not ok:
                return

        # 清空输出区
        self.clear_output()

        # 构建 prompt
        system_prompt = self.build_system_prompt()
        chapter_prompt = self.build_chapter_prompt(self.current_chapter_idx)

        # 初始化对话消息
        self.messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": chapter_prompt},
        ]

        # 开始生成
        self.set_generating(True)
        self.gen_status.configure(text="⏳ 正在生成……")
        self.accumulated_text = ""

        threading.Thread(
            target=self._call_api,
            args=(self.messages.copy(),),
            daemon=True,
        ).start()

    def continue_chapter(self):
        """续写当前章节"""
        if self.generating or self.current_chapter_idx < 0:
            return

        current_content = self.get_output_text()

        # 将已生成内容加入消息
        self.messages.append(
            {"role": "assistant", "content": current_content}
        )
        self.messages.append(
            {"role": "user", "content": self.build_continuation_prompt()}
        )

        self.set_generating(True)
        self.gen_status.configure(text="⏳ 正在续写……")
        self.accumulated_text = current_content

        threading.Thread(
            target=self._call_api,
            args=(self.messages.copy(),),
            daemon=True,
        ).start()

    def regenerate_chapter(self):
        """重新生成当前章节"""
        if self.generating or self.current_chapter_idx < 0:
            return

        ok = messagebox.askyesno(
            "确认重新生成", "将清空当前内容并重新生成，确认？"
        )
        if not ok:
            return

        self.clear_output()
        self.generate_chapter()

    def stop_generation(self):
        """停止生成（通过标记）"""
        self._stop_flag = True
        self.gen_status.configure(text="⏹ 正在停止……")
        self.set_generating(False)

    # ================================================================
    #  API 调用（在子线程中运行）
    # ================================================================

    def _call_api(self, messages):
        """在子线程中调用 DeepSeek API，流式输出"""
        self._stop_flag = False
        try:
            client = OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)
            stream = client.chat.completions.create(
                model=config.MODEL,
                messages=messages,
                max_tokens=config.MAX_TOKENS,
                temperature=config.TEMPERATURE,
                stream=True,
            )

            full_text = self.accumulated_text
            for chunk in stream:
                if self._stop_flag:
                    break

                if chunk.choices[0].delta.content:
                    text = chunk.choices[0].delta.content
                    full_text += text
                    self.queue.put(("text", text))

            # 流结束
            self.queue.put(("done", full_text))

        except Exception as e:
            self.queue.put(("error", str(e)))

    # ================================================================
    #  队列检查（主线程定时轮询）
    # ================================================================

    def _check_queue(self):
        """定时检查消息队列，更新 UI"""
        try:
            while True:
                msg_type, data = self.queue.get_nowait()

                if msg_type == "text":
                    self.append_output(data)

                elif msg_type == "done":
                    full_text = data
                    self.gen_status.configure(text="✓ 生成完成")
                    self.set_generating(False)

                    # 保存内容
                    if self.current_chapter_idx >= 0:
                        self.chapters[self.current_chapter_idx]["content"] = full_text
                        self.refresh_chapter_list()

                    # 自动检查字数并提示续写
                    char_count = len(full_text.replace("\n", "").replace(" ", ""))
                    if char_count < config.CHAPTER_MIN_CHARS:
                        self.gen_status.configure(
                            text=f"⚠ 当前 {char_count} 字，不足 {config.CHAPTER_MIN_CHARS} 字，建议继续生成"
                        )
                    else:
                        # 自动生成摘要
                        self.gen_status.configure(text="📝 正在生成摘要……")
                        threading.Thread(
                            target=self._generate_summary,
                            args=(full_text,),
                            daemon=True,
                        ).start()

                elif msg_type == "status":
                    self.gen_status.configure(text=data)

                elif msg_type == "error":
                    messagebox.showerror("API 错误", f"生成失败：\n\n{data}")
                    self.gen_status.configure(text="✗ 生成失败")
                    self.set_generating(False)

        except Empty:
            pass

        # 持续轮询
        self.root.after(100, self._check_queue)

    # ================================================================
    #  摘要生成
    # ================================================================

    def _generate_summary(self, content):
        """在子线程中生成章节摘要"""
        try:
            client = OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)
            response = client.chat.completions.create(
                model=config.MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个摘要生成助手，为小说章节生成精炼摘要。",
                    },
                    {"role": "user", "content": self.build_summary_prompt(content)},
                ],
                max_tokens=400,
                temperature=0.3,
            )
            summary = response.choices[0].message.content.strip()

            # 存储摘要
            idx = self.current_chapter_idx
            if idx >= 0:
                # 确保摘要列表与章节对齐
                while len(self.chapter_summaries) <= idx:
                    self.chapter_summaries.append("")
                self.chapter_summaries[idx] = summary
                self.chapters[idx]["summary"] = summary

            self.queue.put(("status", f"✓ 完成（已生成摘要）"))

        except Exception as e:
            self.queue.put(("status", f"✓ 完成（摘要生成失败：{e}）"))


def main():
    root = tk.Tk()

    # 设置样式
    style = ttk.Style()
    style.theme_use("clam")  # 使用 clam 主题，在所有平台显示一致

    app = NovelWriterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
