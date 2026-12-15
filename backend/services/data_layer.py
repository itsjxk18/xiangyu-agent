"""
数据与知识层服务
对应PRD第4.2节五层架构 - 数据与知识层
实现FR1状态汇聚与特征准备
"""
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from backend.models.data_models import (
    StatusSnapshot, Order, Vehicle, Station,
    DriverProfile, PriceReference
)
from backend.mock_data import get_mock_data


class DataLayerService:
    """数据与知识层服务"""

    def __init__(self):
        self.mock_data = get_mock_data()
        self._snapshots: Dict[str, StatusSnapshot] = {}

    def generate_snapshot(self, order_ids: List[str] = None) -> StatusSnapshot:
        """
        生成决策时点状态快照（FR1核心功能）

        Args:
            order_ids: 指定运单ID列表，为空则使用所有待排运单

        Returns:
            StatusSnapshot: 状态快照
        """
        snapshot_id = f"SNAP{uuid.uuid4().hex[:8].upper()}"

        # 获取运单
        if order_ids:
            orders = [self.mock_data.get_order(oid) for oid in order_ids]
            orders = [o for o in orders if o is not None]
        else:
            orders = self.mock_data.get_orders()

        # 获取可用车辆
        vehicles = self.mock_data.get_vehicles()

        # 获取场站
        stations = self.mock_data.get_stations()

        # 计算运力紧张度（简化版：根据待排运单与可用车辆比例）
        capacity_tension = self._calculate_capacity_tension(orders, vehicles)

        # 构建快照
        snapshot = StatusSnapshot(
            id=snapshot_id,
            created_at=datetime.now(),
            orders=orders,
            vehicles=vehicles,
            stations=stations,
            price_data=self.mock_data.historical_prices,
            driver_profiles={v.id: v.driver for v in vehicles},
            capacity_tension=capacity_tension,
            season_weight=self._calculate_season_weight()
        )

        self._snapshots[snapshot_id] = snapshot
        return snapshot

    def _calculate_capacity_tension(self, orders: List[Order],
                                    vehicles: List[Vehicle]) -> str:
        """计算运力紧张度"""
        # 简化计算：运单数/车辆数
        ratio = len(orders) / max(len(vehicles), 1)

        if ratio > 0.5:
            return "紧张"
        elif ratio > 0.2:
            return "正常"
        else:
            return "宽松"

    def _calculate_season_weight(self) -> float:
        """计算旺季权重（简化版：根据月份）"""
        month = datetime.now().month
        # 假设春节前（1-2月）和雨季（6月）是旺季
        if month in [1, 2, 6]:
            return 1.2
        return 1.0

    def get_snapshot(self, snapshot_id: str) -> Optional[StatusSnapshot]:
        return self._snapshots.get(snapshot_id)

    def get_schedule_features(self, snapshot: StatusSnapshot) -> Dict:
        """
        提取排程特征组（FR1-R3：与运价特征组共享口径）

        Returns:
            排程所需的特征数据
        """
        features = {
            "snapshot_id": snapshot.id,
            "timestamp": snapshot.created_at,
            "orders": [],
            "vehicles": [],
            "stations": {}
        }

        for order in snapshot.orders:
            features["orders"].append({
                "id": order.id,
                "pickup_station": order.pickup.station_id,
                "delivery_station": order.delivery.station_id,
                "pickup_window": order.pickup.time_window,
                "delivery_window": order.delivery.time_window,
                "vehicle_type": order.vehicle_type,
                "distance_km": order.distance_km,
                "cargo_type": order.cargo_type
            })

        for vehicle in snapshot.vehicles:
            features["vehicles"].append({
                "id": vehicle.id,
                "plate_number": vehicle.plate_number,
                "vehicle_type": vehicle.vehicle_type,
                "current_location": vehicle.current_location,
                "driver_tier": vehicle.driver.tier.value,
                "on_time_rate": vehicle.driver.on_time_rate,
                "is_agreement_fleet": vehicle.is_agreement_fleet,
                "is_location_fresh": vehicle.is_location_fresh()
            })

        for station in snapshot.stations:
            features["stations"][station.id] = {
                "name": station.name,
                "location": station.location,
                "capacity_per_hour": station.capacity_per_hour,
                "current_queue": station.current_queue
            }

        return features

    def get_price_features(self, snapshot: StatusSnapshot) -> Dict:
        """
        提取运价特征组（FR1-R3：与排程特征组共享口径）

        Returns:
            运价所需的特征数据
        """
        features = {
            "snapshot_id": snapshot.id,
            "timestamp": snapshot.created_at,
            "routes": {},
            "market_signals": {
                "capacity_tension": snapshot.capacity_tension,
                "season_weight": snapshot.season_weight
            }
        }

        # 提取涉及的线路
        for order in snapshot.orders:
            route_key = f"{order.pickup.station_id}-{order.delivery.station_id}"
            if route_key not in features["routes"]:
                features["routes"][route_key] = {
                    "order_ids": [],
                    "distance_km": order.distance_km
                }
            features["routes"][route_key]["order_ids"].append(order.id)

        # 添加历史价格数据
        for route_key, price_data in snapshot.price_data.items():
            if route_key in features["routes"]:
                features["routes"][route_key].update(price_data)

        return features

    def get_driver_profile(self, vehicle_id: str) -> Optional[DriverProfile]:
        """获取司机画像"""
        vehicle = self.mock_data.get_vehicle(vehicle_id)
        return vehicle.driver if vehicle else None

    def validate_data_quality(self, snapshot: StatusSnapshot) -> Dict:
        """
        数据质量校验（FR1异常与降级）

        Returns:
            校验结果，包含缺失字段标记
        """
        issues = {
            "is_valid": True,
            "warnings": [],
            "missing_fields": []
        }

        # 检查车辆位置新鲜度
        for vehicle in snapshot.vehicles:
            if not vehicle.is_location_fresh():
                issues["warnings"].append(
                    f"车辆{vehicle.plate_number}位置数据超过30秒未更新"
                )

        # 检查运单时间窗有效性
        for order in snapshot.orders:
            if order.pickup.time_window.start >= order.pickup.time_window.end:
                issues["missing_fields"].append(f"运单{order.id}提货时间窗无效")
                issues["is_valid"] = False

            if order.delivery.time_window.start >= order.delivery.time_window.end:
                issues["missing_fields"].append(f"运单{order.id}卸货时间窗无效")
                issues["is_valid"] = False

        return issues


# 全局单例
_data_service = None


def get_data_service() -> DataLayerService:
    global _data_service
    if _data_service is None:
        _data_service = DataLayerService()
    return _data_service