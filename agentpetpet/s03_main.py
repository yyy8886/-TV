import sys
import os
import asyncio
import threading
import queue
from pathlib import Path

# 添加项目根目录到 Python 路径
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))
# 确保当前目录也在路径中（以便导入同目录模块）
CURRENT_DIR = Path(__file__).parent
sys.path.insert(0, str(CURRENT_DIR))

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLabel, QTextEdit, QLineEdit,
    QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QMenu,
    QMessageBox, QFrame
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject, QPoint
from PyQt5.QtGui import QPixmap, QFont, QColor, QPainter, QBrush, QPen

# 禁用OpenAI tracing避免API key问题
from agents.tracing import set_tracing_disabled
set_tracing_disabled(True)

# 导入原有的Agent模块
from s02_agent import engineer_agent, amap_server
from s01_tools import context_variables, bloodfiend_thirst, family_archive, limbus_briefing

# ==================== Agent异步工作线程 ====================
class AgentWorker(QObject):
    """在单独线程中运行异步Agent"""
    text_chunk = pyqtSignal(str)  # 流式文本块
    message_complete = pyqtSignal(str)  # 完整消息
    agent_switched = pyqtSignal(str)  # Agent切换
    tool_called = pyqtSignal(str)  # 工具调用
    tool_result = pyqtSignal(str)  # 工具结果
    error_occurred = pyqtSignal(str)  # 错误
    
    def __init__(self):
        super().__init__()
        self.input_queue = queue.Queue()
        self.running = True
        self.loop = None
        self.thread = None
        self.messages = []  # 对话历史
        self.current_agent = engineer_agent
        
    def start(self):
        """启动异步事件循环线程"""
        self.thread = threading.Thread(target=self._run_event_loop, daemon=True)
        self.thread.start()
        
    def _run_event_loop(self):
        """在线程中运行异步事件循环"""
        asyncio.set_event_loop(asyncio.new_event_loop())
        self.loop = asyncio.get_event_loop()
        self.loop.run_until_complete(self._agent_loop())
        
    async def _agent_loop(self):
        """主Agent循环"""
        # 连接MCP服务器
        try:
            await amap_server[0].connect()
            print("✅ MCP Server connected")
        except Exception as e:
            self.error_occurred.emit(f"MCP连接失败: {e}")
            
        # 处理用户消息
        while self.running:
            try:
                # 非阻塞获取用户输入
                user_input = await asyncio.get_event_loop().run_in_executor(
                    None, self.input_queue.get, True
                )
                if user_input is None:
                    break
                    
                # 添加用户消息到历史
                self.messages.append({"role": "user", "content": user_input})
                
                # 运行Agent流式响应
                result = await self._run_agent_stream(user_input)
                
                # 更新状态
                self.messages = result.to_input_list()
                self.current_agent = result.last_agent
                
            except queue.Empty:
                await asyncio.sleep(0.1)
            except Exception as e:
                self.error_occurred.emit(f"Agent错误: {e}")
                
    async def _run_agent_stream(self, user_input):
        """运行Agent并收集流式输出"""
        from agents.run import Runner
        
        full_response = ""
        result = Runner.run_streamed(
            self.current_agent,
            input=self.messages,
            context=context_variables
        )
        
        # 处理事件流
        async for event in result.stream_events():
            if event.type == "raw_response_event":
                from openai.types.responses import ResponseTextDeltaEvent
                if isinstance(event.data, ResponseTextDeltaEvent):
                    chunk = event.data.delta
                    full_response += chunk
                    self.text_chunk.emit(chunk)  # 发送文本块
                    
            elif event.type == "agent_updated_stream_event":
                new_agent = event.new_agent.name
                self.agent_switched.emit(new_agent)
                
            elif event.type == "run_item_stream_event":
                if event.name == "tool_called":
                    tool_name = event.item.raw_item.name
                    self.tool_called.emit(tool_name)
                elif event.name == "tool_output":
                    self.tool_result.emit(event.item.output)
                    
        # 消息完成
        self.message_complete.emit(full_response)
        return result
        
    def send_message(self, message):
        """发送用户消息到Agent"""
        self.input_queue.put(message)
        
    def stop(self):
        """停止工作线程"""
        self.running = False
        self.input_queue.put(None)
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop)

# ==================== 主窗口类 ====================
class SanchoPet(QMainWindow):
    """桑丘桌宠主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 初始化UI
        self.init_ui()
        
        # 初始化Agent工作线程
        self.agent_worker = AgentWorker()
        self.agent_worker.text_chunk.connect(self.on_text_chunk)
        self.agent_worker.message_complete.connect(self.on_message_complete)
        self.agent_worker.agent_switched.connect(self.on_agent_switched)
        self.agent_worker.tool_called.connect(self.on_tool_called)
        self.agent_worker.tool_result.connect(self.on_tool_result)
        self.agent_worker.error_occurred.connect(self.on_error)
        self.agent_worker.start()
        
        # 打字机动画相关
        self.current_response = ""  # 当前正在显示的完整响应
        self.displayed_text = ""    # 已显示的文本
        self.typing_timer = QTimer()
        self.typing_timer.timeout.connect(self.type_next_char)
        self.typing_index = 0
        self.is_typing = False
        self.can_skip = True
        self.skip_cooldown = False  # 防连点冷却
        self.message_queue = []  # 消息队列
        
        # 对话停留计时器
        self.stay_timer = QTimer()
        self.stay_timer.setSingleShot(True)
        self.stay_timer.timeout.connect(self.fade_out_dialog)
        
        # 嘴巴动画状态
        self.is_speaking = False
        
        # 窗口拖拽
        self.drag_position = None
        
    def init_ui(self):
        """初始化UI界面"""
        # 窗口设置
        self.setWindowTitle("桑丘 - 拉曼查血魔")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 主容器
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        central_widget.setStyleSheet("background: transparent;")
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # 角色图片
        self.avatar_label = QLabel()
        self.load_avatar("normal1")
        self.avatar_label.setAlignment(Qt.AlignCenter)
        self.avatar_label.setStyleSheet("background: transparent;")
        main_layout.addWidget(self.avatar_label, alignment=Qt.AlignCenter)
        
        # 对话框区域（可点击跳过动画）
        self.dialog_frame = QFrame()
        self.dialog_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 0, 0, 180);
                border-radius: 15px;
                border: 1px solid rgba(255, 255, 255, 50);
            }
        """)
        dialog_layout = QVBoxLayout(self.dialog_frame)
        
        self.dialog_label = QLabel("点击我，与我对话...")
        self.dialog_label.setWordWrap(True)
        self.dialog_label.setStyleSheet("""
            QLabel {
                color: #FFE4C4;
                font-family: Microsoft YaHei;
                font-size: 14px;
                padding: 10px;
                background: transparent;
            }
        """)
        self.dialog_label.setMinimumHeight(60)
        self.dialog_label.setMaximumWidth(400)
        dialog_layout.addWidget(self.dialog_label)
        
        # 点击对话框跳过动画
        self.dialog_frame.mousePressEvent = self.on_dialog_click
        
        main_layout.addWidget(self.dialog_frame, alignment=Qt.AlignCenter)
        
        # 输入区域
        input_layout = QHBoxLayout()
        
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("输入消息... (血魔桑丘在听)")
        self.input_box.setStyleSheet("""
            QLineEdit {
                background-color: rgba(30, 30, 40, 200);
                color: #FFE4C4;
                border: 1px solid #8B0000;
                border-radius: 20px;
                padding: 8px 15px;
                font-family: Microsoft YaHei;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 1px solid #FF4500;
            }
        """)
        self.input_box.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.input_box)
        
        self.send_btn = QPushButton("发送")
        self.send_btn.setStyleSheet("""
            QPushButton {
                background-color: #8B0000;
                color: white;
                border: none;
                border-radius: 20px;
                padding: 8px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #FF4500;
            }
            QPushButton:pressed {
                background-color: #5C0000;
            }
        """)
        self.send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_btn)
        
        main_layout.addLayout(input_layout)
        
        # 设置窗口大小
        self.setFixedSize(450, 550)
        
        # 右键菜单
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        
        # 显示窗口
        self.center_on_screen()
        self.show()
        
    def load_avatar(self, state):
        """加载角色图片"""
        base_path = Path(__file__).parent
        if state == "normal1":
            img_path = base_path / "normal1.png"
        else:
            img_path = base_path / "normal2.png"
            
        if img_path.exists():
            pixmap = QPixmap(str(img_path))
            scaled_pixmap = pixmap.scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.avatar_label.setPixmap(scaled_pixmap)
        else:
            # 如果图片不存在，显示文字占位
            self.avatar_label.setText("🐺\n桑丘")
            self.avatar_label.setStyleSheet("font-size: 48px; color: #8B0000;")
            
    def set_speaking(self, speaking):
        """设置说话状态（嘴巴动画）"""
        if speaking != self.is_speaking:
            self.is_speaking = speaking
            if speaking:
                self.load_avatar("normal2")
            else:
                self.load_avatar("normal1")
                
    def center_on_screen(self):
        """窗口居中显示"""
        screen = QApplication.primaryScreen().geometry()
        self.move(
            screen.width() // 2 - self.width() // 2,
            screen.height() // 2 - self.height() // 2
        )
        
    def mousePressEvent(self, event):
        """鼠标按下 - 实现窗口拖拽"""
        if event.button() == Qt.LeftButton:
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
            
    def mouseMoveEvent(self, event):
        """鼠标移动 - 拖拽窗口"""
        if event.buttons() == Qt.LeftButton and self.drag_position:
            self.move(event.globalPos() - self.drag_position)
            event.accept()
            
    def show_context_menu(self, position):
        """显示右键菜单"""
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: rgba(20, 20, 30, 220);
                color: #FFE4C4;
                border: 1px solid #8B0000;
                border-radius: 8px;
            }
            QMenu::item {
                padding: 8px 30px;
            }
            QMenu::item:selected {
                background-color: #8B0000;
            }
        """)
        
        # 角色信息
        info_action = menu.addAction("📖 桑丘档案")
        menu.addSeparator()
        
        # 三个额外功能（符合角色设定）
        thirst_action = menu.addAction("🩸 血魔能力：吸血冲动")
        family_action = menu.addAction("📜 拉曼查家族档案")
        limbus_action = menu.addAction("📋 边狱任务简报")
        menu.addSeparator()
        
        # 其他功能
        reset_action = menu.addAction("🔄 重置对话")
        menu.addSeparator()
        exit_action = menu.addAction("❌ 退出")
        
        # 连接信号
        info_action.triggered.connect(self.show_character_info)
        thirst_action.triggered.connect(lambda: self.show_custom_response(bloodfiend_thirst()))
        family_action.triggered.connect(lambda: self.show_custom_response(family_archive()))
        limbus_action.triggered.connect(lambda: self.show_custom_response(limbus_briefing()))
        reset_action.triggered.connect(self.reset_conversation)
        exit_action.triggered.connect(self.close)
        
        menu.exec_(self.mapToGlobal(position))
        
    def show_character_info(self):
        """显示角色信息"""
        info = """【桑丘 - 拉曼查血魔】

姓名：桑丘
身份：唐吉诃德的第二眷属、养女
年龄：400+ 岁
种族：高阶血魔（Bloodfiend）

外貌：金色短发、赤红眼眸
性格：理性、严谨、不苟言笑

背景：
曾是绝望濒死的人类，被唐吉诃德转化为血魔，
加入拉曼查（La Manchaland）家族。
忠诚守护家族，吐槽唐吉诃德的中二冲动。

能力：
超越“都市之星”级的怪力、高速、高耐久、
超强再生（靠吸血维持）"""
        
        self.show_custom_response(info)
        
    def show_custom_response(self, response_text):
        """显示自定义响应（用于右键菜单功能）"""
        # 停止当前打字机动画
        self.stop_typing()
        # 显示完整文本
        self.dialog_label.setText(response_text)
        self.set_speaking(True)
        # 启动停留计时
        self.stay_timer.start(3000)
        # 3秒后停止说话动画
        QTimer.singleShot(3000, lambda: self.set_speaking(False))
        
    def reset_conversation(self):
        """重置对话历史"""
        self.agent_worker.messages = []
        self.agent_worker.current_agent = engineer_agent
        self.dialog_label.setText("对话已重置...")
        QTimer.singleShot(1500, lambda: self.dialog_label.setText("点击我，与我对话..."))
        
    def send_message(self):
        """发送用户消息"""
        message = self.input_box.text().strip()
        if not message:
            return
            
        # 清空输入框
        self.input_box.clear()
        
        # 显示用户消息到对话框
        user_display = f"👤 我: {message}"
        self.dialog_label.setText(user_display)
        
        # 停止当前打字机动画
        self.stop_typing()
        
        # 发送到Agent
        self.agent_worker.send_message(message)
        
    def stop_typing(self):
        """停止当前打字机动画"""
        if self.typing_timer.isActive():
            self.typing_timer.stop()
        self.is_typing = False
        self.set_speaking(False)
        self.stay_timer.stop()
        
    def on_text_chunk(self, chunk):
        """接收Agent文本块 - 启动打字机效果"""
        if not self.is_typing:
            # 开始新的响应
            self.current_response = ""
            self.displayed_text = ""
            self.typing_index = 0
            self.is_typing = True
            self.can_skip = True
            self.skip_cooldown = False
            self.dialog_label.setText("")
            self.set_speaking(True)
            
        self.current_response += chunk
        # 如果打字机未运行，启动它
        if not self.typing_timer.isActive():
            self.typing_timer.start(30)  # 每30ms打一个字
            
    def type_next_char(self):
        """打字机逐字显示"""
        if self.typing_index < len(self.current_response):
            self.displayed_text += self.current_response[self.typing_index]
            self.dialog_label.setText(self.displayed_text)
            self.typing_index += 1
        else:
            # 打字完成
            self.typing_timer.stop()
            self.is_typing = False
            
    def on_message_complete(self, full_message):
        """Agent消息完成"""
        # 确保显示完整消息
        if self.displayed_text != full_message:
            self.dialog_label.setText(full_message)
            self.displayed_text = full_message
            
        self.is_typing = False
        
        # 启动停留计时（2秒后淡出，如果没有下一句）
        self.stay_timer.start(2000)
        
        # 3秒后停止说话动画
        QTimer.singleShot(3000, lambda: self.set_speaking(False))
        
    def on_dialog_click(self, event):
        """点击对话框 - 跳过动画/显示完整对话"""
        if self.is_typing and self.can_skip and not self.skip_cooldown:
            # 跳过动画，直接显示完整内容
            self.typing_timer.stop()
            self.dialog_label.setText(self.current_response)
            self.displayed_text = self.current_response
            self.typing_index = len(self.current_response)
            self.is_typing = False
            
            # 防连点冷却
            self.skip_cooldown = True
            QTimer.singleShot(500, lambda: setattr(self, 'skip_cooldown', False))
            
    def fade_out_dialog(self):
        """淡出对话框（清空文本）"""
        self.dialog_label.setText("")
        self.set_speaking(False)
        
    def on_agent_switched(self, agent_name):
        """Agent切换回调"""
        self.dialog_label.setText(f"[系统] 转接到 {agent_name}...")
        QTimer.singleShot(1500, lambda: self.dialog_label.setText(""))
        
    def on_tool_called(self, tool_name):
        """工具调用回调"""
        print(f"[工具] 调用: {tool_name}")
        
    def on_tool_result(self, result):
        """工具结果回调"""
        print(f"[结果] {result}")
        
    def on_error(self, error_msg):
        """错误回调"""
        self.dialog_label.setText(f"⚠️ 错误: {error_msg}")
        QTimer.singleShot(3000, lambda: self.dialog_label.setText(""))
        
    def closeEvent(self, event):
        """关闭窗口事件"""
        self.agent_worker.stop()
        event.accept()

# ==================== 程序入口 ====================
def main():
    app = QApplication(sys.argv)
    
    # 设置应用样式
    app.setStyle('Fusion')
    
    # 创建并显示桌宠
    pet = SanchoPet()
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()