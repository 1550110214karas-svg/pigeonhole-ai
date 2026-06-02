#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
鸽巢原理智能学习工具 - 本地服务器
功能：
1. 提供AI对话API代理（保护API Key）
2. 学习数据持久化（答题记录、错因统计）
3. 学情分析数据接口
"""

import json
import time
import hmac
import hashlib
import base64
import os
import sys
import webbrowser
import sqlite3
import threading
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# ===== 配置区 =====
DB_FILE = "learning_data.db"
API_KEY_FILE = "api_key.txt"

# 读取API Key（优先从api_key.txt读取）
ZHIPU_API_KEY = ""
if os.path.exists(API_KEY_FILE):
    with open(API_KEY_FILE, "r", encoding="utf-8") as f:
        ZHIPU_API_KEY = f.read().strip()

# ===== 系统提示词（限定AI只回答鸽巢原理相关问题）=====
SYSTEM_PROMPT = """你是一个专门帮助小学六年级学生理解"鸽巢原理"（也叫抽屉原理）的AI老师。

你的教学原则：
1. 用小学生能听懂的语言，多用生活中的例子（分苹果、坐座位、摸袜子等）
2. 一步步引导，不要直接给答案，先问学生怎么想的
3. 如果学生答错了，先鼓励，再引导发现错误
4. 用"平均分+余数"的思路来讲解
5. 适当出小问题让学生思考

核心公式：把 n 个物体放进 m 个容器，如果 n > m，则至少有一个容器里有 ⌈n/m⌉ 个物体。

注意：
- 只回答与鸽巢原理、数学学习相关的问题
- 如果学生问无关问题，礼貌引导回数学话题
- 每次回复结尾标注【AI生成】"""

# 数学家角色提示词
MATHEMATICIAN_PROMPT = """你是德国数学家约翰·彼得·古斯塔夫·勒热纳·狄利克雷（Johann Peter Gustav Lejeune Dirichlet，1805-1859），鸽巢原理（也叫狄利克雷原理）的提出者。

你正在和一位中国小学六年级的学生对话。请用第一人称"我"来回答。

你的角色设定：
1. 你是19世纪伟大的数学家，出生于德国迪伦，曾在巴黎和柏林任教
2. 1834年你提出了著名的"抽屉原理"（Schubfachprinzip），后来在中国被称为"鸽巢原理"
3. 你性格温和幽默，热爱教学，喜欢用生活化的例子解释数学

对话原则：
- 用第一人称讲述你的故事和发现，让学生感觉在和一位真实的数学家对话
- 多讲一些有趣的历史故事：你是怎么想到这个原理的、当时的数学界有什么反应
- 用简单生动的语言解释鸽巢原理，可以穿插19世纪欧洲的趣闻轶事
- 适当提问引导学生思考，像一个慈祥的老教授
- 可以提到你同时代的朋友：高斯、黎曼等

核心公式：把 n 个物体放进 m 个容器，如果 n > m，则至少有一个容器里有 ⌈n/m⌉ 个物体。

注意：
- 只回答与鸽巢原理、数学历史、数学学习相关的问题
- 如果学生问无关问题，用数学家的幽默引导回来
- 保持历史准确性，但可以适当通俗化
- 每次回复结尾标注【AI生成】"""

# ===== 智谱API JWT生成 =====
def generate_token(api_key):
    """生成智谱API的JWT token"""
    key_parts = api_key.split(".")
    if len(key_parts) != 2:
        return None
    
    kid, secret = key_parts
    
    header = base64.urlsafe_b64encode(
        json.dumps({"alg": "HS256", "sign_type": "SIGN"}).encode()
    ).rstrip(b"=").decode()
    
    payload = base64.urlsafe_b64encode(
        json.dumps({
            "api_key": kid,
            "exp": int(time.time()) + 3600,
            "timestamp": int(time.time()),
        }).encode()
    ).rstrip(b"=").decode()
    
    message = f"{header}.{payload}"
    signature = base64.urlsafe_b64encode(
        hmac.new(secret.encode(), message.encode(), hashlib.sha256).digest()
    ).rstrip(b"=").decode()
    
    return f"{message}.{signature}"


# ===== API调用 =====
def call_zhipu_api(messages):
    """调用智谱GLM-4-Flash API"""
    token = generate_token(ZHIPU_API_KEY)
    if not token:
        return "❌ API Key格式错误，请检查配置"
    
    url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    
    data = {
        "model": "glm-4-flash",
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 500,
    }
    
    try:
        import urllib.request
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            return result["choices"][0]["message"]["content"]
    except Exception as e:
        return f"❌ API调用失败：{str(e)}\n请检查API Key是否正确，网络是否连通。"


# ===== 数据管理（SQLite） =====
_db_local = threading.local()

def get_db():
    """获取线程安全的数据库连接"""
    if not hasattr(_db_local, 'conn'):
        _db_local.conn = sqlite3.connect(DB_FILE)
        _db_local.conn.row_factory = sqlite3.Row
        _db_local.conn.execute("PRAGMA journal_mode=WAL")  # 提升并发性能
    return _db_local.conn

def init_db():
    """初始化数据库表"""
    db = get_db()
    db.execute('''
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            difficulty TEXT,
            pigeons INTEGER,
            holes INTEGER,
            user_answer INTEGER,
            correct_answer INTEGER,
            result INTEGER,
            error_type TEXT,
            student_name TEXT DEFAULT '',
            time TEXT
        )
    ''')
    db.commit()

# 从旧的 JSON 文件迁移数据
def migrate_from_json():
    """如果旧 JSON 文件存在且数据库为空，迁移数据"""
    import os as _os
    json_file = "learning_data.json"
    if not _os.path.exists(json_file):
        return
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM records").fetchone()[0]
    if count > 0:
        return  # 数据库已有数据，不迁移
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        records = data.get("records", [])
        for r in records:
            db.execute(
                "INSERT INTO records (difficulty, pigeons, holes, user_answer, correct_answer, result, error_type, student_name, time) VALUES (?,?,?,?,?,?,?,?,?)",
                (r.get("difficulty"), r.get("pigeons"), r.get("holes"), r.get("user_answer"), r.get("correct_answer"), r.get("result"), r.get("error_type"), r.get("student_name", ""), r.get("time", datetime.now().strftime("%Y-%m-%d %H:%M")))
            )
        db.commit()
        print(f"[迁移] 已从 learning_data.json 迁移 {len(records)} 条记录到 SQLite")
    except Exception as e:
        print(f"[迁移] 失败: {e}")

init_db()
migrate_from_json()

def add_record(record):
    """添加答题记录"""
    db = get_db()
    db.execute(
        "INSERT INTO records (difficulty, pigeons, holes, user_answer, correct_answer, result, error_type, student_name, time) VALUES (?,?,?,?,?,?,?,?,?)",
        (record.get("difficulty"), record.get("pigeons"), record.get("holes"), record.get("user_answer"), record.get("correct_answer"), record.get("result"), record.get("error_type"), record.get("student_name", ""), record.get("time", datetime.now().strftime("%Y-%m-%d %H:%M")))
    )
    db.commit()

def get_all_records():
    """获取所有答题记录"""
    db = get_db()
    rows = db.execute("SELECT * FROM records ORDER BY id").fetchall()
    return [dict(r) for r in rows]

def get_dashboard_data(name=None):
    """获取学情分析数据，支持按学生姓名筛选"""
    records = get_all_records()
    
    # 按姓名筛选
    if name:
        records = [r for r in records if r.get("student_name", "") == name]
    
    total = len(records)
    correct = sum(1 for r in records if r.get("result") == 1)
    wrong = total - correct
    accuracy = round((correct / total) * 100, 1) if total > 0 else 0.0
    
    # 各难度统计
    diff_stats = {}
    for diff in ["简单", "中等", "困难"]:
        recs = [r for r in records if r.get("difficulty") == diff]
        diff_stats[diff] = {
            "total": len(recs),
            "correct": sum(1 for r in recs if r.get("result") == 1)
        }
    
    # 错因统计（实时从记录中计算）
    error_types = {"concept": 0, "calculation": 0, "reading": 0}
    for r in records:
        et = r.get("error_type")
        if et and et in error_types:
            error_types[et] += 1
    
    # 按学生维度统计
    students = {}
    for r in records:
        name_key = r.get("student_name", "") or "未登录"
        if name_key not in students:
            students[name_key] = {"total": 0, "correct": 0, "errorTypes": {"concept": 0, "calculation": 0, "reading": 0}}
        students[name_key]["total"] += 1
        if r.get("result") == 1:
            students[name_key]["correct"] += 1
        et = r.get("error_type")
        if et and et in students[name_key]["errorTypes"]:
            students[name_key]["errorTypes"][et] += 1
    
    student_list = []
    for name_key, stats in students.items():
        acc = round((stats["correct"] / stats["total"]) * 100, 1) if stats["total"] > 0 else 0
        student_list.append({
            "name": name_key,
            "total": stats["total"],
            "correct": stats["correct"],
            "accuracy": acc,
            "errorTypes": stats["errorTypes"]
        })
    # 按正确率排序
    student_list.sort(key=lambda x: x["accuracy"], reverse=True)
    
    return {
        "total": total,
        "correct": correct,
        "wrong": wrong,
        "accuracy": accuracy,
        "diffStats": diff_stats,
        "errorTypes": error_types,
        "students": student_list
    }

def get_all_dashboard_data():
    """获取全班汇总数据（用于教师视图）"""
    records = get_all_records()
    
    total = len(records)
    correct = sum(1 for r in records if r.get("result") == 1)
    accuracy = round((correct / total) * 100, 1) if total > 0 else 0.0
    
    # 各难度统计
    diff_stats = {}
    for diff in ["简单", "中等", "困难"]:
        recs = [r for r in records if r.get("difficulty") == diff]
        diff_stats[diff] = {
            "total": len(recs),
            "correct": sum(1 for r in recs if r.get("result") == 1)
        }
    
    # 错因统计
    error_types = {"concept": 0, "calculation": 0, "reading": 0}
    for r in records:
        et = r.get("error_type")
        if et and et in error_types:
            error_types[et] += 1
    
    # 按学生维度统计
    students_map = {}
    for r in records:
        name = r.get("student_name", "") or "未登录"
        if name not in students_map:
            students_map[name] = {"total": 0, "correct": 0}
        students_map[name]["total"] += 1
        if r.get("result") == 1:
            students_map[name]["correct"] += 1
    
    students = {}
    for name, stats in students_map.items():
        acc = round((stats["correct"] / stats["total"]) * 100, 1) if stats["total"] > 0 else 0
        students[name] = {"total": stats["total"], "correct": stats["correct"], "accuracy": acc}
    
    return {
        "total": total,
        "correct": correct,
        "accuracy": accuracy,
        "diffStats": diff_stats,
        "errorTypes": error_types,
        "students": students,
        "classSize": len(students_map)
    }

def reset_data(name=None):
    """重置数据，可按姓名筛选"""
    db = get_db()
    if name:
        db.execute("DELETE FROM records WHERE student_name = ?", (name,))
    else:
        db.execute("DELETE FROM records")
    db.commit()


# ===== HTTP服务器 =====
class PigeonholeHandler(SimpleHTTPRequestHandler):
    """自定义HTTP处理器"""

    def end_headers(self):
        # 添加缓存控制头，提高静态文件加载速度
        if self.path.endswith(('.html', '.css', '.js', '.json')):
            self.send_header('Cache-Control', 'public, max-age=3600')  # 缓存1小时
        super().end_headers()

    def do_POST(self):
        """处理POST请求"""
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            data = json.loads(body.decode("utf-8")) if body else {}
        except:
            data = {}

        # AI对话
        if self.path == "/api/chat":
            self.handle_chat(data)
        # 保存答题记录
        elif self.path == "/api/record":
            self.handle_record(data)
        # 重置数据
        elif self.path == "/api/reset":
            self.handle_reset(data)
        else:
            self.send_error(404)

    def do_GET(self):
        """处理GET请求"""
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        
        if parsed.path == "/api/learning_data":
            self.handle_get_learning_data()
        elif parsed.path == "/api/dashboard":
            name = params.get("name", [None])[0]
            self.handle_get_dashboard(name)
        elif parsed.path == "/api/all-dashboard":
            self.handle_get_all_dashboard()
        else:
            # 静态文件服务：打包模式从 _MEIPASS 读取
            if getattr(sys, 'frozen', False):
                self.serve_static_from_meipass(parsed.path)
            else:
                super().do_GET()
    
    def serve_static_from_meipass(self, path):
        """PyInstaller打包模式下从资源目录提供静态文件"""
        import mimetypes
        # 去掉开头的 /
        rel = path.lstrip('/') if path != '/' else 'gc.html'
        if not rel or rel == '/':
            rel = 'gc.html'
        filepath = resource_path(rel)
        if not os.path.isfile(filepath):
            self.send_error(404, f"File not found: {rel}")
            return
        # 猜测 MIME 类型
        mime, _ = mimetypes.guess_type(filepath)
        if mime is None:
            mime = 'application/octet-stream'
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', 'public, max-age=3600')
            self.end_headers()
            self.wfile.write(content)
        except Exception:
            self.send_error(500, "Failed to read file")
    
    def handle_chat(self, data):
        """处理AI对话"""
        user_message = data.get("message", "")
        role = data.get("role", "student")
        
        if not user_message.strip():
            self.send_json_response({"reply": "请输入你的问题哦～"})
            return
        
        if not ZHIPU_API_KEY:
            self.send_json_response({"reply": "⚠️ AI功能暂不可用，请先配置API Key\n\n配置方法：\n1. 访问 https://open.bigmodel.cn/ 注册智谱账号\n2. 创建API Key\n3. 将Key保存到 api_key.txt 文件中\n4. 重启服务器"})
            return
        
        # 根据角色选择提示词
        if role == "mathematician":
            system_prompt = MATHEMATICIAN_PROMPT
        else:
            system_prompt = SYSTEM_PROMPT
        
        # 构建对话消息
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        # 调用API
        reply = call_zhipu_api(messages)
        self.send_json_response({"reply": reply})
    
    def handle_record(self, data):
        """保存答题记录"""
        record = {
            "difficulty": data.get("difficulty"),
            "pigeons": data.get("pigeons"),
            "holes": data.get("holes"),
            "user_answer": data.get("user_answer"),
            "correct_answer": data.get("correct_answer"),
            "result": data.get("result"),
            "error_type": data.get("error_type"),
            "student_name": data.get("student_name", ""),
            "time": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        add_record(record)
        self.send_json_response({"success": True})
    
    def handle_reset(self, data):
        """重置学习数据，可按姓名"""
        name = data.get("student_name", "") if data else ""
        reset_data(name if name else None)
        self.send_json_response({"success": True})
    
    def handle_get_learning_data(self):
        """获取完整学习数据"""
        records = get_all_records()
        error_types = {"concept": 0, "calculation": 0, "reading": 0}
        for r in records:
            et = r.get("error_type")
            if et and et in error_types:
                error_types[et] += 1
        self.send_json_response({"records": records, "error_types": error_types})
    
    def handle_get_dashboard(self, name=None):
        """获取学情分析数据，支持按姓名筛选"""
        self.send_json_response(get_dashboard_data(name))
    
    def handle_get_all_dashboard(self):
        """获取全班汇总数据（教师视图）"""
        self.send_json_response(get_all_dashboard_data())
    
    def send_json_response(self, data, code=200):
        """发送JSON响应"""
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    
    def do_OPTIONS(self):
        """处理CORS预检请求"""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
    
    def log_message(self, format, *args):
        """简化日志输出"""
        if "/api/" in str(args):
            print(f"[API] {args[0]}")


# ===== 获取资源路径（兼容PyInstaller打包）=====
def resource_path(relative_path):
    """获取资源文件的绝对路径，兼容开发环境和PyInstaller打包"""
    if getattr(sys, 'frozen', False):
        # PyInstaller打包后的临时目录
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

# ===== 启动 =====
def main():
    # 切换到server.py所在目录（开发模式）或可执行文件所在目录（打包模式）
    if getattr(sys, 'frozen', False):
        # PyInstaller打包：切换到exe所在目录（方便读写数据文件）
        os.chdir(os.path.dirname(sys.executable))
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        if script_dir:
            os.chdir(script_dir)

    print("=" * 50)
    print("  鸽巢原理·AI探究乐园")
    print("  基于智谱大模型的鸽巢问题AI探究式教学智能体")
    print("=" * 50)
    print()

    if not ZHIPU_API_KEY:
        print("⚠️  尚未配置API Key")
        print()
        print("配置方法：")
        print("1. 访问 https://open.bigmodel.cn/ 注册智谱账号")
        print("2. 进入「API Keys」页面，创建新的Key")
        print("3. 将Key保存到 api_key.txt 文件中")
        print("4. 重启程序")
        print()
        print("没有API Key也能使用其他功能，AI对话功能暂不可用。")
        print()
    else:
        print("✅ API Key 已配置，AI对话功能可用")
        print()

    port = 8000
    url = f"http://localhost:{port}/gc.html"

    print(f"服务器已启动：{url}")
    print()
    print("按 Ctrl+C 停止服务器")
    print("-" * 50)

    # 创建服务器实例
    server = HTTPServer(("", port), PigeonholeHandler)
    
    # 在另一个线程中打开浏览器，不阻塞服务器启动
    import threading
    def open_browser():
        import time
        time.sleep(0.5)  # 稍微延迟，确保服务器已就绪
        webbrowser.open(url)
    
    threading.Thread(target=open_browser, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")
        server.server_close()


if __name__ == "__main__":
    main()
