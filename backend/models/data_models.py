"""
象屿智运平台 - 公路车货匹配智能体
核心数据模型定义

对应PRD第6章数据需求
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional
import json


class OrderStatus(Enum):
    """运单状态（对应PRD表8）"""
    PENDING = "待排"
    PLAN_GENERATED = "方案已生成"
    CONFIRMING = "待确认"
    CONFIRMED = "已确认"
    OVERWRITTEN = "已覆写"
    WRITTEN_BACK = "已回写"
    EXECUTING = "执行中"
    ABNORMAL = "异常中"
    COMPLETED = "已完成"


class VehicleTier(Enum):
    """运力分层标签（对应FR5）"""
    PREFERRED = "优先合作"
    NORMAL = "常规合作"
    WATCH = "观察"


class AnomalyLevel(Enum):
    """异常等级（对应PRD表28）"""
    L1_HINT = "L1 提示"
    L2_ATTENTION = "L2 关注"
    L3_IMPACT = "L3 影响"


class TimeWindow:
    """时间窗"""
    def __init__(self, start: datetime, end: datetime):
        self.start = start
        self.end = end

    def contains(self, t: datetime) -> bool:
        return self.start <= t <= self.end

    def overlap(self, other: 'TimeWindow') -> bool:
        return self.start <= other.end and other.start <= self.end

    def __repr__(self):
        return f"{self.start.strftime('%m-%d %H:%M')} ~ {self.end.strftime('%m-%d %H:%M')}"


@dataclass
class Station:
    """场站（对应FR2硬约束：场站能力）"""
    id: str
    name: str
    location: tuple  # (lat, lng)
    capacity_per_hour: int  # 每小时装卸能力
    current_queue: int = 0  # 当前排队数量

    def is_available(self, time_slot: TimeWindow) -> bool:
        """检查时段是否可用"""
        hours = (time_slot.end - time_slot.start).total_seconds() / 3600
        max_capacity = int(self.capacity_per_hour * hours)
        return self.current_queue < max_capacity


@dataclass
class Waypoint:
    """运输节点"""
    station_id: str
    station_name: str
    location: tuple
    time_window: TimeWindow
    cargo_type: str = "大宗货物"
    vehicle_type_required: str = "9.6米"
    weight_ton: float = 30.0


@dataclass
class Order:
    """运单（对应FR1、FR2）"""
    id: str
    pickup: Waypoint
    delivery: Waypoint
    distance_km: float
    cargo_type: str
    vehicle_type: str
    status: OrderStatus = OrderStatus.PENDING
    assigned_vehicle_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    estimated_price: Optional[float] = None  # 司机报价
    actual_price: Optional[float] = None  # 成交价格
    plan_id: Optional[str] = None

    def to_dict(self):
        return {
            "id": self.id,
            "pickup": f"{self.pickup.station_name} -> {self.pickup.time_window}",
            "delivery": f"{self.delivery.station_name} -> {self.delivery.time_window}",
            "distance_km": self.distance_km,
            "cargo_type": self.cargo_type,
            "vehicle_type": self.vehicle_type,
            "status": self.status.value,
            "assigned_vehicle": self.assigned_vehicle_id
        }


@dataclass
class DriverProfile:
    """司机画像（对应FR1、FR5）"""
    id: str
    name: str
    phone: str
    tier: VehicleTier = VehicleTier.NORMAL
    on_time_rate: float = 0.9  # 准点率
    cancel_rate: float = 0.05  # 取消率
    frequent_routes: list = field(default_factory=list)  # 常跑线路
    credit_score: float = 80.0  # 信用分
    total_orders: int = 0
    completed_orders: int = 0


@dataclass
class Vehicle:
    """车辆（对应FR1、FR2）"""
    id: str
    plate_number: str
    vehicle_type: str
    capacity_ton: float
    current_location: tuple  # (lat, lng)
    driver: DriverProfile
    is_agreement_fleet: bool = False  # 是否协议车队
    last_position_update: datetime = field(default_factory=datetime.now)
    current_order_id: Optional[str] = None  # 当前执行的运单

    def distance_to(self, location: tuple) -> float:
        """计算到目标位置的近似距离（简化版）"""
        import math
        lat1, lng1 = self.current_location
        lat2, lng2 = location
        # 简化的欧几里得距离，实际应使用Haversine
        return math.sqrt((lat1 - lat2) ** 2 + (lng1 - lng2) ** 2) * 111  # 约111km/度

    def is_location_fresh(self, max_seconds: int = 30) -> bool:
        """位置是否新鲜（FR1降级规则）"""
        elapsed = (datetime.now() - self.last_position_update).total_seconds()
        return elapsed <= max_seconds


@dataclass
class SchedulePlan:
    """排程方案（对应FR2输出）"""
    id: str
    created_at: datetime
    expires_at: datetime
    assignments: list = field(default_factory=list)  # List[OrderAssignment]
    score: float = 0.0
    score_dimensions: dict = field(default_factory=dict)  # 各维度得分
    decision_basis: list = field(default_factory=list)  # 决策依据
    is_primary: bool = True  # 是否主方案
    alternative_reason: str = ""  # 与主方案的差异说明

    def to_dict(self):
        return {
            "id": self.id,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
            "expires_at": self.expires_at.strftime("%Y-%m-%d %H:%M"),
            "assignments": [a.to_dict() for a in self.assignments],
            "score": self.score,
            "score_dimensions": self.score_dimensions,
            "decision_basis": self.decision_basis,
            "is_primary": self.is_primary
        }


@dataclass
class OrderAssignment:
    """运单指派（方案中的一条）"""
    order_id: str
    vehicle_id: str
    pickup_time: datetime
    delivery_time: datetime
    empty_mileage_km: float = 0.0  # 空驶里程
    time_window_margin: float = 0.0  # 时间窗裕度（分钟）
    return_trip_feasible: bool = False  # 回程可行性


@dataclass
class PriceReference:
    """运价参考（对应FR3输出）"""
    route_id: str
    route_name: str
    reference_range: tuple  # (lower, upper)
    median_price: float
    sample_count: int
    sample_window_days: int
    confidence: str = "高"  # 可信度
    is_sample_insufficient: bool = False

    def is_deviated(self, price: float) -> tuple:
        """判断报价是否偏离"""
        if price > self.reference_range[1]:
            deviation = (price - self.reference_range[1]) / self.reference_range[1]
            if deviation <= 0.2:
                return True, "轻微偏离", f"报价高于区间上限约{deviation*100:.0f}%"
            else:
                return True, "明显偏离", f"报价高于区间上限约{deviation*100:.0f}%"
        elif price < self.reference_range[0]:
            deviation = (self.reference_range[0] - price) / self.reference_range[0]
            if deviation <= 0.2:
                return True, "轻微偏离", f"报价低于区间下限约{deviation*100:.0f}%"
            else:
                return True, "明显偏离", f"报价低于区间下限约{deviation*100:.0f}%"
        return False, "", ""


@dataclass
class AnomalyEvent:
    """异常事件（对应FR4）"""
    id: str
    vehicle_id: str
    order_id: str
    anomaly_type: str  # "停滞", "偏航", "超时", "进度偏慢"
    level: AnomalyLevel
    detected_at: datetime
    description: str
    affected_orders: list = field(default_factory=list)  # 受影响的后续运单
    suggestion: str = ""
    is_resolved: bool = False


@dataclass
class OverrideRecord:
    """覆写记录（对应FR6）"""
    id: str
    plan_id: str
    operator_id: str
    original_assignments: list
    modified_assignments: list
    reason_category: str  # 价格原因、司机指定、客户要求等
    reason_detail: str = ""
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class StatusSnapshot:
    """状态快照（对应FR1输出）"""
    id: str
    created_at: datetime
    orders: list = field(default_factory=list)
    vehicles: list = field(default_factory=list)
    stations: list = field(default_factory=list)
    price_data: dict = field(default_factory=dict)
    driver_profiles: dict = field(default_factory=dict)
    capacity_tension: str = "正常"  # 宽松/正常/紧张
    season_weight: float = 1.0

    def to_dict(self):
        return {
            "id": self.id,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "order_count": len(self.orders),
            "vehicle_count": len(self.vehicles),
            "capacity_tension": self.capacity_tension
        }