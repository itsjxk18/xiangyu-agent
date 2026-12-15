"""
组合排程算法
对应PRD FR2 - 核心功能
实现：约束过滤 -> 启发式构造 -> 局部搜索改进
"""
import uuid
import random
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from backend.models.data_models import (
    Order, Vehicle, SchedulePlan, OrderAssignment,
    StatusSnapshot, Station
)


class SchedulingAlgorithm:
    """组合排程算法"""

    # 评分权重（对应PRD表20，可由运营配置）
    DEFAULT_WEIGHTS = {
        "empty_mileage": 0.30,      # 空驶里程
        "driver_quality": 0.25,     # 司机履约质量
        "time_margin": 0.20,        # 时间窗裕度
        "return_trip": 0.15,        # 回程可行性
        "fleet_priority": 0.10      # 运力分层与协议车队
    }

    def __init__(self, weights: Dict[str, float] = None):
        self.weights = weights or self.DEFAULT_WEIGHTS.copy()

    def solve(self, snapshot: StatusSnapshot,
              max_iterations: int = 1000) -> Tuple[SchedulePlan, List[SchedulePlan]]:
        """
        求解排程方案

        Args:
            snapshot: 状态快照
            max_iterations: 局部搜索最大迭代次数

        Returns:
            (主方案, [备选方案列表])
        """
        orders = snapshot.orders
        vehicles = snapshot.vehicles

        if not orders:
            return self._empty_plan(), []

        # 步骤1：约束过滤（FR2-R1）
        feasible_assignments = self._filter_feasible(orders, vehicles, snapshot.stations)

        if not feasible_assignments:
            return self._infeasible_plan(orders, "无可行指派组合"), []

        # 步骤2：构造初始方案（贪心启发式）
        initial_plan = self._construct_initial(orders, vehicles, feasible_assignments)

        # 步骤3：局部搜索改进
        improved_plan = self._local_search(initial_plan, orders, vehicles,
                                           feasible_assignments, max_iterations)

        # 步骤4：计算评分
        self._calculate_score(improved_plan, orders, vehicles)

        # 步骤5：生成备选方案
        alternatives = self._generate_alternatives(
            improved_plan, orders, vehicles, feasible_assignments
        )

        return improved_plan, alternatives

    def _filter_feasible(self, orders: List[Order], vehicles: List[Vehicle],
                         stations: List[Station]) -> Dict[str, List]:
        """
        硬约束过滤（FR2表19）

        Returns:
            {order_id: [feasible_vehicle_ids]}
        """
        feasible = {}

        for order in orders:
            feasible[order.id] = []

            for vehicle in vehicles:
                # 硬约束1：车型匹配
                if not self._check_vehicle_type(order, vehicle):
                    continue

                # 硬约束2：时间窗冲突
                if not self._check_time_window(order, vehicle):
                    continue

                # 硬约束3：场站能力
                if not self._check_station_capacity(order, vehicle, stations):
                    continue

                # 硬约束4：司机连续驾驶时限（简化）
                if not self._check_driving_limit(vehicle):
                    continue

                feasible[order.id].append(vehicle.id)

        return feasible

    def _check_vehicle_type(self, order: Order, vehicle: Vehicle) -> bool:
        """检查车型匹配"""
        # 简化：要求车辆类型一致或更大
        type_order = {"9.6米": 1, "13米": 2, "17.5米": 3}
        return type_order.get(vehicle.vehicle_type, 0) >= type_order.get(order.vehicle_type, 0)

    def _check_time_window(self, order: Order, vehicle: Vehicle) -> bool:
        """检查时间窗"""
        # 简化检查：车辆当前位置到提货点的时间是否早于提货时间窗结束
        # 这里用距离估算时间（假设平均速度60km/h）
        distance = vehicle.distance_to(order.pickup.location)
        estimated_hours = distance / 60

        # 如果预计到达时间晚于提货时间窗结束，则不可行
        # 简化处理：假设当前时间为参考
        return estimated_hours < 4  # 4小时内可达

    def _check_station_capacity(self, order: Order, vehicle: Vehicle,
                                stations: List[Station]) -> bool:
        """检查场站能力"""
        # 简化：检查提货场站是否可用
        pickup_station = next((s for s in stations if s.id == order.pickup.station_id), None)
        if pickup_station:
            return pickup_station.is_available(order.pickup.time_window)
        return True

    def _check_driving_limit(self, vehicle: Vehicle) -> bool:
        """检查司机连续驾驶时限"""
        # 简化：优先合作和常规合作司机可连续驾驶
        # 观察级司机限制更多
        return vehicle.driver.tier.value != "观察"

    def _construct_initial(self, orders: List[Order], vehicles: List[Vehicle],
                           feasible: Dict[str, List]) -> SchedulePlan:
        """
        构造初始方案（贪心启发式）

        策略：按运单优先级排序，优先分配给评分最高的车辆
        """
        assignments = []
        used_vehicles = set()

        # 按提货时间窗排序
        sorted_orders = sorted(orders, key=lambda o: o.pickup.time_window.start)

        for order in sorted_orders:
            if order.id not in feasible or not feasible[order.id]:
                continue

            # 选择评分最高的车辆
            best_vehicle = None
            best_score = -float('inf')

            for vid in feasible[order.id]:
                if vid in used_vehicles:
                    continue

                vehicle = next((v for v in vehicles if v.id == vid), None)
                if not vehicle:
                    continue

                score = self._evaluate_assignment(order, vehicle)
                if score > best_score:
                    best_score = score
                    best_vehicle = vehicle

            if best_vehicle:
                used_vehicles.add(best_vehicle.id)
                assignment = self._create_assignment(order, best_vehicle)
                assignments.append(assignment)

        plan = SchedulePlan(
            id=f"PLAN{uuid.uuid4().hex[:8].upper()}",
            created_at=datetime.now(),
            expires_at=datetime.now() + timedelta(minutes=30),
            assignments=assignments,
            is_primary=True
        )

        # 添加决策依据
        plan.decision_basis = self._generate_decision_basis(plan, orders, vehicles)

        return plan

    def _evaluate_assignment(self, order: Order, vehicle: Vehicle) -> float:
        """评估单个指派的质量"""
        score = 0.0

        # 司机质量分
        score += vehicle.driver.on_time_rate * 30

        # 距离分（越近越好）
        distance = vehicle.distance_to(order.pickup.location)
        score += max(0, 30 - distance)

        # 协议车队加分
        if vehicle.is_agreement_fleet:
            score += 10

        # 常跑线路加分
        if order.pickup.station_id in [r[0] for r in vehicle.driver.frequent_routes]:
            score += 15

        return score

    def _create_assignment(self, order: Order, vehicle: Vehicle) -> OrderAssignment:
        """创建指派记录"""
        # 估算时间
        distance = vehicle.distance_to(order.pickup.location)
        travel_hours = distance / 60

        pickup_time = order.pickup.time_window.start + timedelta(hours=min(travel_hours, 1))
        delivery_time = order.delivery.time_window.start

        # 计算空驶里程（简化）
        empty_mileage = distance

        # 时间窗裕度（分钟）
        margin = (order.pickup.time_window.end - pickup_time).total_seconds() / 60

        # 回程可行性
        return_trip = self._check_return_trip(order, vehicle)

        return OrderAssignment(
            order_id=order.id,
            vehicle_id=vehicle.id,
            pickup_time=pickup_time,
            delivery_time=delivery_time,
            empty_mileage_km=round(empty_mileage, 1),
            time_window_margin=round(margin, 1),
            return_trip_feasible=return_trip
        )

    def _check_return_trip(self, order: Order, vehicle: Vehicle) -> bool:
        """检查回程可行性"""
        # 简化：卸货地是否在司机常跑线路中
        delivery_station = order.delivery.station_id
        frequent_stations = [r[0] for r in vehicle.driver.frequent_routes]
        return delivery_station in frequent_stations

    def _local_search(self, plan: SchedulePlan, orders: List[Order],
                      vehicles: List[Vehicle], feasible: Dict[str, List],
                      max_iterations: int) -> SchedulePlan:
        """
        局部搜索改进

        策略：随机交换两个指派，如果改善则保留
        """
        best_plan = plan
        best_score = self._quick_score(plan)

        for _ in range(max_iterations):
            # 随机选择两个指派进行交换
            if len(best_plan.assignments) < 2:
                break

            i, j = random.sample(range(len(best_plan.assignments)), 2)

            # 创建临时方案
            temp_assignments = best_plan.assignments.copy()
            temp_assignments[i], temp_assignments[j] = temp_assignments[j], temp_assignments[i]

            temp_plan = SchedulePlan(
                id=best_plan.id,
                created_at=best_plan.created_at,
                expires_at=best_plan.expires_at,
                assignments=temp_assignments,
                is_primary=True
            )

            # 验证可行性
            if not self._validate_feasibility(temp_plan, feasible):
                continue

            temp_score = self._quick_score(temp_plan)

            if temp_score > best_score:
                best_plan = temp_plan
                best_score = temp_score

        return best_plan

    def _quick_score(self, plan: SchedulePlan) -> float:
        """快速评分（用于搜索过程中）"""
        if not plan.assignments:
            return 0

        total_empty = sum(a.empty_mileage_km for a in plan.assignments)
        total_margin = sum(a.time_window_margin for a in plan.assignments)
        return_trip_count = sum(1 for a in plan.assignments if a.return_trip_feasible)

        # 简化评分
        return -total_empty + total_margin + return_trip_count * 50

    def _validate_feasibility(self, plan: SchedulePlan,
                              feasible: Dict[str, List]) -> bool:
        """验证方案可行性"""
        for assignment in plan.assignments:
            if assignment.order_id not in feasible:
                return False
            if assignment.vehicle_id not in feasible[assignment.order_id]:
                return False
        return True

    def _calculate_score(self, plan: SchedulePlan, orders: List[Order],
                         vehicles: List[Vehicle]):
        """计算完整评分（FR2表20）- 0-5分制"""
        if not plan.assignments:
            plan.score = 0
            return

        # 空驶里程得分
        empty_mileage_score = self._score_empty_mileage(plan)

        # 司机质量得分
        driver_quality_score = self._score_driver_quality(plan, vehicles)

        # 时间窗裕度得分
        time_margin_score = self._score_time_margin(plan)

        # 回程可行性得分
        return_trip_score = self._score_return_trip(plan)

        # 运力分层得分
        fleet_priority_score = self._score_fleet_priority(plan, vehicles)

        # 各维度转换为0-5分
        plan.score_dimensions = {
            "empty_mileage": round(empty_mileage_score * 5, 2),
            "driver_quality": round(driver_quality_score * 5, 2),
            "time_margin": round(time_margin_score * 5, 2),
            "return_trip": round(return_trip_score * 5, 2),
            "fleet_priority": round(fleet_priority_score * 5, 2)
        }

        # 加权总分（0-5分）
        plan.score = round(
            empty_mileage_score * self.weights["empty_mileage"] +
            driver_quality_score * self.weights["driver_quality"] +
            time_margin_score * self.weights["time_margin"] +
            return_trip_score * self.weights["return_trip"] +
            fleet_priority_score * self.weights["fleet_priority"],
            2
        ) * 5

    def _score_empty_mileage(self, plan: SchedulePlan) -> float:
        """空驶里程评分（越小越好）"""
        if not plan.assignments:
            return 0

        avg_empty = sum(a.empty_mileage_km for a in plan.assignments) / len(plan.assignments)
        # 归一化：假设200km为满分基准
        return max(0, 1 - avg_empty / 200)

    def _score_driver_quality(self, plan: SchedulePlan,
                              vehicles: List[Vehicle]) -> float:
        """司机质量评分"""
        if not plan.assignments:
            return 0

        total_quality = 0
        for assignment in plan.assignments:
            vehicle = next((v for v in vehicles if v.id == assignment.vehicle_id), None)
            if vehicle:
                total_quality += vehicle.driver.on_time_rate

        return total_quality / len(plan.assignments)

    def _score_time_margin(self, plan: SchedulePlan) -> float:
        """时间窗裕度评分"""
        if not plan.assignments:
            return 0

        avg_margin = sum(a.time_window_margin for a in plan.assignments) / len(plan.assignments)
        # 归一化：假设120分钟为满分
        return min(1, avg_margin / 120)

    def _score_return_trip(self, plan: SchedulePlan) -> float:
        """回程可行性评分"""
        if not plan.assignments:
            return 0

        feasible_count = sum(1 for a in plan.assignments if a.return_trip_feasible)
        return feasible_count / len(plan.assignments)

    def _score_fleet_priority(self, plan: SchedulePlan,
                              vehicles: List[Vehicle]) -> float:
        """运力分层评分"""
        if not plan.assignments:
            return 0

        total_score = 0
        for assignment in plan.assignments:
            vehicle = next((v for v in vehicles if v.id == assignment.vehicle_id), None)
            if vehicle:
                if vehicle.driver.tier.value == "优先合作":
                    total_score += 1.0
                elif vehicle.driver.tier.value == "常规合作":
                    total_score += 0.7
                if vehicle.is_agreement_fleet:
                    total_score += 0.3

        return total_score / len(plan.assignments)

    def _generate_alternatives(self, primary: SchedulePlan, orders: List[Order],
                               vehicles: List[Vehicle],
                               feasible: Dict[str, List]) -> List[SchedulePlan]:
        """
        生成备选方案（FR2-R5：至少一个维度优于主方案）

        策略：生成不同偏好的方案
        """
        alternatives = []

        # 备选方案1：侧重空驶里程最小
        alt1 = self._construct_alt_focused_on_empty_mileage(
            orders, vehicles, feasible
        )
        if alt1 and alt1.assignments:
            self._calculate_score(alt1, orders, vehicles)
            alt1.is_primary = False
            alt1.alternative_reason = "空驶里程更短，但时间窗裕度可能较小"
            alternatives.append(alt1)

        # 备选方案2：侧重司机质量
        alt2 = self._construct_alt_focused_on_driver(
            orders, vehicles, feasible
        )
        if alt2 and alt2.assignments:
            self._calculate_score(alt2, orders, vehicles)
            alt2.is_primary = False
            alt2.alternative_reason = "优先选择高质量司机，但空驶里程可能较长"
            alternatives.append(alt2)

        return alternatives

    def _construct_alt_focused_on_empty_mileage(self, orders, vehicles, feasible):
        """构造侧重空驶里程的方案"""
        assignments = []
        used_vehicles = set()

        for order in orders:
            if order.id not in feasible or not feasible[order.id]:
                continue

            best_vehicle = None
            best_distance = float('inf')

            for vid in feasible[order.id]:
                if vid in used_vehicles:
                    continue
                vehicle = next((v for v in vehicles if v.id == vid), None)
                if vehicle:
                    dist = vehicle.distance_to(order.pickup.location)
                    if dist < best_distance:
                        best_distance = dist
                        best_vehicle = vehicle

            if best_vehicle:
                used_vehicles.add(best_vehicle.id)
                assignments.append(self._create_assignment(order, best_vehicle))

        return SchedulePlan(
            id=f"PLAN{uuid.uuid4().hex[:8].upper()}_ALT1",
            created_at=datetime.now(),
            expires_at=datetime.now() + timedelta(minutes=30),
            assignments=assignments,
            is_primary=False
        )

    def _construct_alt_focused_on_driver(self, orders, vehicles, feasible):
        """构造侧重司机质量的方案"""
        assignments = []
        used_vehicles = set()

        for order in orders:
            if order.id not in feasible or not feasible[order.id]:
                continue

            best_vehicle = None
            best_quality = 0

            for vid in feasible[order.id]:
                if vid in used_vehicles:
                    continue
                vehicle = next((v for v in vehicles if v.id == vid), None)
                if vehicle:
                    quality = vehicle.driver.on_time_rate
                    if vehicle.driver.tier.value == "优先合作":
                        quality += 0.1
                    if quality > best_quality:
                        best_quality = quality
                        best_vehicle = vehicle

            if best_vehicle:
                used_vehicles.add(best_vehicle.id)
                assignments.append(self._create_assignment(order, best_vehicle))

        return SchedulePlan(
            id=f"PLAN{uuid.uuid4().hex[:8].upper()}_ALT2",
            created_at=datetime.now(),
            expires_at=datetime.now() + timedelta(minutes=30),
            assignments=assignments,
            is_primary=False
        )

    def _generate_decision_basis(self, plan: SchedulePlan, orders: List[Order],
                                 vehicles: List[Vehicle]) -> List[str]:
        """生成决策依据"""
        basis = []

        if plan.assignments:
            assigned_orders = [a.order_id for a in plan.assignments]
            basis.append(f"本方案共安排{len(plan.assignments)}笔运单")

            # 检查是否有未指派运单
            unassigned = [o.id for o in orders if o.id not in assigned_orders]
            if unassigned:
                basis.append(f"运单{', '.join(unassigned[:3])}等暂未找到可行车辆，建议补充运力")

            # 关键约束说明
            if any(not a.return_trip_feasible for a in plan.assignments):
                basis.append("部分运单卸货地不在司机常跑线路，回程组织需额外关注")

        return basis

    def _empty_plan(self) -> SchedulePlan:
        return SchedulePlan(
            id=f"PLAN{uuid.uuid4().hex[:8].upper()}",
            created_at=datetime.now(),
            expires_at=datetime.now() + timedelta(minutes=30),
            assignments=[],
            decision_basis=["无待排运单"]
        )

    def _infeasible_plan(self, orders: List[Order], reason: str) -> SchedulePlan:
        return SchedulePlan(
            id=f"PLAN{uuid.uuid4().hex[:8].upper()}",
            created_at=datetime.now(),
            expires_at=datetime.now() + timedelta(minutes=30),
            assignments=[],
            decision_basis=[reason]
        )

    def local_reschedule(self, existing_plan: SchedulePlan,
                         new_orders: List[Order],
                         vehicles: List[Vehicle],
                         stations: List[Station]) -> Tuple[SchedulePlan, str]:
        """
        局部重排（FR2-R2：仅对受影响子集重新求解）

        Returns:
            (新方案, 差异说明)
        """
        # 识别受影响的运单
        affected_order_ids = set()
        for new_order in new_orders:
            # 查找可能冲突的既有指派
            for assignment in existing_plan.assignments:
                order = next((o for o in new_orders if o.id == new_order.id), None)
                if order:
                    affected_order_ids.add(assignment.order_id)
                    affected_order_ids.add(new_order.id)

        # 生成差异说明
        diff_desc = f"新增{len(new_orders)}笔运单，影响{len(affected_order_ids)}笔既有运单"

        # 重新求解受影响部分
        # 简化：直接调用完整求解
        temp_snapshot = StatusSnapshot(
            id=f"TEMP{uuid.uuid4().hex[:6]}",
            created_at=datetime.now(),
            orders=new_orders,
            vehicles=vehicles,
            stations=stations
        )

        new_plan, _ = self.solve(temp_snapshot)

        return new_plan, diff_desc


# 全局单例
_algorithm = None


def get_scheduling_algorithm() -> SchedulingAlgorithm:
    global _algorithm
    if _algorithm is None:
        _algorithm = SchedulingAlgorithm()
    return _algorithm