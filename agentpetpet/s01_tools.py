# 修改导入方式以使用正确的openai-agents包
from agents.tool import function_tool
import sys
from pathlib import Path

# 🔥 自动获取项目根目录（agent-craft-main）
ROOT_DIR = Path(__file__).parent.parent  # 自动向上找根目录
SW_SCRIPTS = ROOT_DIR / "solidworks-automation-skill" / "scripts"
# 加入Python路径
sys.path.insert(0, str(SW_SCRIPTS))

# 全局上下文，所有 Agent 共享
context_variables = {
    "user_name": "主人",
}

# 新增 SolidWorks 工具
@function_tool
def sw_create_part(length: float = 50, width: float = 30, height: float = 10):
    """创建一个长方体零件
    Args:
        length: 长度 mm
        width: 宽度 mm
        height: 高度 mm
    """
    try:
        import sys
        sys.path.insert(0, r"E:\agent-craft-main\solidworks-automation-skill/scripts")
        from sw_connect import connect_solidworks, mm, new_document
        from sw_part import start_sketch, sketch_rectangle, end_sketch, extrude_boss

        sw, model = connect_solidworks()
        model = new_document(sw, "part")

        start_sketch(model, "Front Plane")
        sketch_rectangle(model, 0, 0, mm(length), mm(width))
        end_sketch(model)
        extrude_boss(model, "Sketch1", mm(height))

        return f"✅ 零件创建完成：{length}×{width}×{height} mm"
    except Exception as e:
        return f"❌ 失败：{str(e)}"

@function_tool
def sw_export_to_step(file_path: str = "C:/temp/part.step"):
    """导出STEP文件"""
    try:
        import sys
        sys.path.insert(0, r"E:\agent-craft-main\solidworks-automation-skill/scripts")
        from sw_connect import connect_solidworks, open_document
        from sw_export import export_to_step

        sw, model = connect_solidworks()
        export_to_step(model, file_path)
        return f"✅ 导出成功：{file_path}"
    except Exception as e:
        return f"❌ 失败：{str(e)}"

# ========== 新增符合角色设定的三个功能 ==========
# 注意：这些函数仅供右键菜单直接调用，不需要 @function_tool 装饰器
def bloodfiend_thirst():
    """血魔能力：吸血冲动 - 展示桑丘的血魔能力"""
    return "🩸 血魔之力觉醒！我的吸血冲动在低语...不过别担心，拉曼查的戒律约束着我。当前血液渴望度：37%"

def family_archive():
    """家族档案 - 查询拉曼查家族成员信息"""
    return "📜 拉曼查家族名录：\n• 唐吉诃德（家主，永远的骑士精神）\n• 桑丘（血魔眷属，家族守护者）\n• 罗西南多（战马，其实也是血魔）\n• 其他眷属：7名沉睡成员"

def limbus_briefing():
    """边狱任务简报 - 获取当前任务信息"""
    return "📋 边狱公司任务简报 #0421：\n目标：回收『黄金树枝』碎片\n地点：K公司巢穴\n危险等级：★★★☆☆\n备注：避免与公司安保部队直接冲突"