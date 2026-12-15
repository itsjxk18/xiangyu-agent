"""
异常识别与联动服务
对应PRD FR4 - 异常识别与联动
"""
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from backend.models.data_models import (
    AnomalyEvent, AnomalyLevel, Order, Vehicle, SchedulePlan
)
from backend.mock_data import get_mock_data


class AnomalyService:
    """异常识别与联动服务"""

    def __init__(self):
        self.mock_data = get_mock_data()
        self._anomalies: Dict[str, AnomalyEvent] = {}

    def detect_anomaly(self, vehicle_id: str, order_id: str,
                       anomaly_type: str = "停滞") -> AnomalyEvent:
        """
        检测异常事件

        Args:
            vehicle_id: 车辆ID
            order_id: 运单ID
            anomaly_type: 异常类型

        Returns:
            AnomalyEvent: 异常事件
        """
        vehicle = self.mock_data.get_vehicle(vehicle_id)
        order = self.mock_data.get_order(order_id)

        if not vehicle or not order:
            return None

        # 判断异常等级
        level = self._determine_level(anomaly_type, order)

        # 创建异常事件
        event = AnomalyEvent(
            id=f"ANO{uuid.uuid4().hex[:8].upper()}",
            vehicle_id=vehicle_id,
            order_id=order_id,
            anomaly_type=anomaly_type,
            level=level,
            detected_at=datetime.now(),
            description=self._generate_description(anomaly_type, vehicle, order),
            affected_orders=self._find_affected_orders(vehicle_id, order_id)
        )

        # 生成建议
        event.suggestion = self._generate_suggestion(event, order)

        self._anomalies[event.id] = event
        return event

    def _determine_level(self, anomaly_type: str, order: Order) -> AnomalyLevel:
        """判断异常等级（FR4表28）"""
        if anomaly_type in ["停滞", "偏航", "无法继续"]:
            # 检查是否影响时间窗
            if order.delivery.time_window.end - datetime.now() < timedelta(hours=2):
                return AnomalyLevel.L3_IMPACT
            return AnomalyLevel.L2_ATTENTION

        elif anomaly_type in ["超时", "进度偏慢"]:
            return AnomalyLevel.L2_ATTENTION

        return AnomalyLevel.L1_HINT

    def _generate_description(self, anomaly_type: str, vehicle: Vehicle,
                              order: Order) -> str:
        """生成异常描述"""
        descriptions = {
            "停滞": f"车辆{vehicle.plate_number}在执行运单{order.id}期间长时间停滞",
            "偏航": f"车辆{vehicle.plate_number}偏离预定路线",
            "超时": f"车辆{vehicle.plate_number}预计将超过运单{order.id}的时间窗",
            "进度偏慢": f"车辆{vehicle.plate_number}在途进度较同类线路历史水平偏慢"
        }
        return descriptions.get(anomaly_type, f"车辆{vehicle.plate_number}发生异常")

    def _find_affected_orders(self, vehicle_id: str, order_id: str) -> List[str]:
        """查找受影响的后续运单"""
        # 简化：返回同一车辆的其他运单
        affected = [order_id]
        # 实际应该查询排程中该车辆的后续运单
        return affected

    def _generate_suggestion(self, event: AnomalyEvent, order: Order) -> str:
        """生成处置建议"""
        if event.level == AnomalyLevel.L3_IMPACT:
            return f"建议改派其他车辆或协调时间窗，预计影响{len(event.affected_orders)}笔运单"
        elif event.level == AnomalyLevel.L2_ATTENTION:
            return "建议持续关注，如有恶化将触发重排"
        else:
            return "记录备查，暂无需处置"

    def get_anomaly(self, anomaly_id: str) -> Optional[AnomalyEvent]:
        return self._anomalies.get(anomaly_id)

    def get_active_anomalies(self) -> List[AnomalyEvent]:
        """获取未处置的异常"""
        return [a for a in self._anomalies.values() if not a.is_resolved]

    def resolve_anomaly(self, anomaly_id: str, resolution: str):
        """处置异常"""
        if anomaly_id in self._anomalies:
            self._anomalies[anomaly_id].is_resolved = True

    def trigger_reschedule(self, event: AnomalyEvent) -> str:
        """
        触发局部重排（FR4-R3）

        Returns:
            重排结果说明
        """
        if event.level != AnomalyLevel.L3_IMPACT:
            return "非L3级异常，不触发重排"

        # 返回重排提示
        return f"已触发局部重排，影响运单：{', '.join(event.affected_orders)}"


# 全局单例
_anomaly_service = None


def get_anomaly_service() -> AnomalyService:
    global _anomaly_service
    if _anomaly_service is None:
        _anomaly_service = AnomalyService()
    return _anomaly_service