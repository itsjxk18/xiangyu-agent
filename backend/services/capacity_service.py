"""
回程组织与运力运营服务
对应PRD FR5 - 回程组织与运力运营
"""
from datetime import datetime
from typing import List, Dict, Optional
from backend.models.data_models import Vehicle, DriverProfile, VehicleTier
from backend.mock_data import get_mock_data


class CapacityService:
    """运力运营服务"""

    def __init__(self):
        self.mock_data = get_mock_data()

    def get_capacity_tension(self) -> str:
        """获取当前运力紧张度"""
        orders = self.mock_data.get_orders()
        vehicles = self.mock_data.get_vehicles()

        ratio = len(orders) / max(len(vehicles), 1)

        if ratio > 0.5:
            return "紧张"
        elif ratio > 0.2:
            return "正常"
        return "宽松"

    def get_return_trip_recommendations(self, vehicle_id: str) -> List[Dict]:
        """
        获取回程货源推荐（FR5-R3）

        基于司机当前运输任务的卸货地与历史常跑线路生成
        """
        vehicle = self.mock_data.get_vehicle(vehicle_id)
        if not vehicle:
            return []

        recommendations = []
        driver = vehicle.driver

        # 获取司机常跑线路
        frequent_stations = [r[1] for r in driver.frequent_routes]

        # 简化：从待排运单中筛选可能的回程货源
        orders = self.mock_data.get_orders()

        for order in orders:
            # 检查卸货地是否在司机常跑线路中
            if order.pickup.station_name in frequent_stations:
                recommendations.append({
                    "order_id": order.id,
                    "route": f"{order.pickup.station_name} -> {order.delivery.station_name}",
                    "estimated_price": order.estimated_price,
                    "match_score": 0.8
                })

        # 限制推荐数量
        return recommendations[:3]

    def update_driver_tier(self, driver_id: str) -> VehicleTier:
        """
        更新司机分层标签（FR5-R2）

        依据司机日常履约表现生成
        """
        vehicle = None
        for v in self.mock_data.get_vehicles():
            if v.driver.id == driver_id:
                vehicle = v
                break

        if not vehicle:
            return VehicleTier.NORMAL

        driver = vehicle.driver

        # 根据履约表现更新分层
        if driver.on_time_rate >= 0.9 and driver.cancel_rate <= 0.05:
            return VehicleTier.PREFERRED
        elif driver.on_time_rate >= 0.8:
            return VehicleTier.NORMAL
        return VehicleTier.WATCH

    def get_tier_statistics(self) -> Dict[str, int]:
        """获取分层统计"""
        stats = {"优先合作": 0, "常规合作": 0, "观察": 0}

        for vehicle in self.mock_data.get_vehicles():
            tier = vehicle.driver.tier.value
            if tier in stats:
                stats[tier] += 1

        return stats


# 全局单例
_capacity_service = None


def get_capacity_service() -> CapacityService:
    global _capacity_service
    if _capacity_service is None:
        _capacity_service = CapacityService()
    return _capacity_service