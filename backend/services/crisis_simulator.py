"""
危机场景模拟器
预设异常场景，用于演示危机处理能力
"""
import uuid
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, field


@dataclass
class CrisisScenario:
    """危机场景"""
    id: str
    type: str
    title: str
    description: str
    severity: str  # 低/中/高/严重
    affected_orders: List[str] = field(default_factory=list)
    suggested_actions: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)


class CrisisSimulator:
    """危机场景模拟器"""

    # 预设危机场景
    PRESET_SCENARIOS = [
        {
            "type": "车辆故障",
            "title": "🚛 车辆途中故障",
            "description": "执行运单ORD001的车辆闽A12345在高速上抛锚，无法继续行驶，预计需要4小时维修。",
            "severity": "高",
            "suggested_actions": [
                "立即联系附近备用车辆接驳",
                "通知客户可能延迟",
                "安排维修拖车"
            ]
        },
        {
            "type": "交通堵塞",
            "title": "🚧 严重交通堵塞",
            "description": "沈海高速泉州段发生严重交通事故，预计堵塞3小时以上，影响5笔在途运单。",
            "severity": "中",
            "suggested_actions": [
                "评估绕行路线可行性",
                "通知客户延迟风险",
                "考虑部分订单改期"
            ]
        },
        {
            "type": "天气预警",
            "title": "🌧️ 台风天气预警",
            "description": "台风'梅花'预计6小时后登陆厦门，象屿码头可能关闭12-24小时，影响所有在港作业。",
            "severity": "严重",
            "suggested_actions": [
                "提前暂停码头作业",
                "在途车辆就近避险",
                "客户沟通改期安排"
            ]
        },
        {
            "type": "司机突发状况",
            "title": "👤 司机突发疾病",
            "description": "司机张师傅在运输途中感到不适，需要紧急就医，当前运单ORD003需要紧急处理。",
            "severity": "高",
            "suggested_actions": [
                "安排最近车辆接应",
                "协助司机就医",
                "重新分配运单"
            ]
        },
        {
            "type": "场站拥堵",
            "title": "🏗️ 场站严重拥堵",
            "description": "福州马尾港当前排队车辆超过30辆，预计等待时间超过6小时，影响3笔待提货运单。",
            "severity": "中",
            "suggested_actions": [
                "协调场站优先处理",
                "调整提货时间窗",
                "考虑分流到附近场站"
            ]
        },
        {
            "type": "货物异常",
            "title": "📦 货物损坏报告",
            "description": "客户报告ORD005运输的钢材有轻微锈蚀，要求拍照确认并协商处理方案。",
            "severity": "低",
            "suggested_actions": [
                "联系司机现场拍照",
                "联系保险公司报备",
                "与客户协商补偿方案"
            ]
        },
        {
            "type": "系统故障",
            "title": "💻 GPS系统故障",
            "description": "多辆运输车辆的GPS信号丢失，无法实时监控位置和状态，影响异常检测功能。",
            "severity": "中",
            "suggested_actions": [
                "联系司机电话确认位置",
                "安排技术人员排查",
                "启动人工监控预案"
            ]
        }
    ]

    def __init__(self):
        self._active_crisis: Optional[CrisisScenario] = None
        self._crisis_history: List[CrisisScenario] = []

    def get_preset_scenarios(self) -> List[Dict]:
        """获取预设危机场景列表"""
        return self.PRESET_SCENARIOS

    def simulate_crisis(self, scenario_type: str, custom_description: str = None) -> CrisisScenario:
        """
        模拟危机场景

        Args:
            scenario_type: 场景类型
            custom_description: 自定义描述（可选）

        Returns:
            CrisisScenario: 危机场景
        """
        # 查找预设场景
        preset = None
        for s in self.PRESET_SCENARIOS:
            if s["type"] == scenario_type:
                preset = s
                break

        if preset is None:
            preset = self.PRESET_SCENARIOS[0]  # 默认第一个

        # 创建危机场景
        crisis = CrisisScenario(
            id=f"CRISIS{uuid.uuid4().hex[:8].upper()}",
            type=preset["type"],
            title=preset["title"],
            description=custom_description or preset["description"],
            severity=preset["severity"],
            suggested_actions=preset["suggested_actions"],
            affected_orders=[f"ORD{i:03d}" for i in range(1, 4)]  # 模拟影响订单
        )

        self._active_crisis = crisis
        self._crisis_history.append(crisis)

        return crisis

    def get_active_crisis(self) -> Optional[CrisisScenario]:
        """获取当前活跃危机"""
        return self._active_crisis

    def resolve_crisis(self, crisis_id: str):
        """解决危机"""
        if self._active_crisis and self._active_crisis.id == crisis_id:
            self._active_crisis = None

    def get_crisis_history(self) -> List[CrisisScenario]:
        """获取危机历史"""
        return self._crisis_history

    def get_severity_color(self, severity: str) -> str:
        """获取严重程度的颜色"""
        colors = {
            "低": "#28a745",
            "中": "#ffc107",
            "高": "#fd7e14",
            "严重": "#dc3545"
        }
        return colors.get(severity, "#6c757d")


# 全局单例
_crisis_simulator = None


def get_crisis_simulator() -> CrisisSimulator:
    global _crisis_simulator
    if _crisis_simulator is None:
        _crisis_simulator = CrisisSimulator()
    return _crisis_simulator