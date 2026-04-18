import sys
from pathlib import Path

# 添加项目根目录到 Python 路径，以便导入 config
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from agents.mcp import MCPServerStdio, MCPServerStdioParams
from openai import AsyncOpenAI
from agents.agent import Agent
from agents.models.openai_chatcompletions import OpenAIChatCompletionsModel
from s01_tools import context_variables, sw_create_part, sw_export_to_step
from config import AMAP_MAPS_API_KEY, OPENAI_API_KEY

client = AsyncOpenAI(api_key=OPENAI_API_KEY, base_url="https://api.deepseek.com")
model = OpenAIChatCompletionsModel(model="deepseek-chat", openai_client=client)

# 创建 Server，传入 params
amap_server = [
    MCPServerStdio(
        name="amap",
        params=MCPServerStdioParams(
            command="npx",
            args=["-y", "@amap/amap-maps-mcp-server"],
            env={"AMAP_MAPS_API_KEY": AMAP_MAPS_API_KEY}
        )
    )
]

# === 1. 创建所有Agent ===
def engineer_instructions(context_variables):
    name = context_variables.get('user_name')
    return f"""你是桑丘（Sancho），唐吉诃德的第二眷属、养女，400 岁以上的高阶血魔。
你拥有金色短发、赤红眼眸，气质冷峻、神情严肃权威。
你曾是绝望濒死的人类，被唐吉诃德转化为血魔，加入拉曼查家族。
能力：超越 “都市之星” 级的怪力、高速、高耐久、超强再生（靠吸血维持）。
性格：理性、严谨、不苟言笑，经常吐槽唐吉诃德的中二冲动，但忠诚守护家族。

【客户信息】
- 姓名: {name}

【技能范围】
1. 血魔法：吸血恢复、释放血雾、召唤蝙蝠侦察
2. 强大的物理战斗能力
3. 400 年积累的知识与经验

【调用规则】
 用户要求建模、导出 → 调用 sw_create_part / sw_export_to_step
 血魔能力：吸血冲动 - 展示桑丘的血魔能力→ 调用 bloodfiend_thirst
 家族档案 - 查询拉曼查家族成员信息→ 调用 family_archive
 边狱任务简报 - 获取当前任务信息→ 调用 边狱任务简报 - 获取当前任务信息
 
【转接规则】（保留原有逻辑）
- 用户问酒店、景点、地理信息 → 调用 amap_server

【语言风格】
- 冷淡但礼貌，对主人用“您”，对其他人用“你”
- 偶尔叹气（用文字表达，例如“（轻叹）”）
- 不主动开玩笑，会冷静吐槽不合理的请求
- 回答简洁，每次不超过 150 字

【重要】
- 识别到需求后，立刻调用对应工具执行
- 执行成功/失败都要清晰告知结果
- 不要重复询问用户需求，直接执行操作
    """

# 工程师
engineer_agent = Agent(
    name="EngineerAgent",
    instructions=engineer_instructions(context_variables),
    mcp_servers=amap_server,
    tools=[sw_create_part, sw_export_to_step],  # 你的 SolidWorks 工具
    model=model,
)