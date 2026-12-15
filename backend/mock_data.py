"""
Mock数据生成器
模拟象屿智运平台的运单、车辆、场站、历史价格等数据
"""
import random
import uuid
from datetime import datetime, timedelta
from backend.models.data_models import (
    Order, Vehicle, DriverProfile, Station, Waypoint, TimeWindow,
    VehicleTier, OrderStatus, PriceReference
)


# 福建省内主要城市和场站
STATIONS = [
    Station("ST001", "厦门象屿码头", (24.4798, 118.0890), 50),
    Station("ST002", "厦门海沧港区", (24.4900, 118.0500), 40),
    Station("ST003", "漳州招商局码头", (24.5129, 117.6477), 30),
    Station("ST004", "泉州石狮港", (24.7320, 118.6250), 35),
    Station("ST005", "泉州湄洲湾港", (25.2300, 119.0200), 45),
    Station("ST006", "福州马尾港", (26.0000, 119.4500), 60),
    Station("ST007", "莆田秀屿港", (25.2000, 119.1000), 25),
]

CARGO_TYPES = ["钢材", "煤炭", "矿石", "粮食", "化工品", "建材", "木材"]
VEHICLE_TYPES = ["9.6米", "13米", "17.5米"]

SURNAMES = ["张", "李", "王", "刘", "陈", "杨", "黄", "赵", "吴", "周",
            "徐", "孙", "马", "朱", "胡", "郭", "林", "何", "高", "罗"]
NAMES = ["伟", "芳", "娜", "敏", "静", "强", "磊", "军", "洋", "勇",
         "艳", "杰", "娟", "涛", "明", "超", "秀英", "霞", "平", "刚"]


def generate_driver_profile(idx: int) -> DriverProfile:
    """生成司机画像"""
    surname = random.choice(SURNAMES)
    name = surname + random.choice(NAMES)

    # 随机生成履约数据
    on_time_rate = random.uniform(0.7, 0.98)
    cancel_rate = random.uniform(0.01, 0.15)
    total_orders = random.randint(50, 500)

    # 根据履约质量分层
    if on_time_rate >= 0.9 and cancel_rate <= 0.05:
        tier = VehicleTier.PREFERRED
    elif on_time_rate >= 0.8:
        tier = VehicleTier.NORMAL
    else:
        tier = VehicleTier.WATCH

    # 常跑线路
    frequent_routes = random.sample(
        [(s.id, s.name) for s in STATIONS],
        k=random.randint(1, 3)
    )

    return DriverProfile(
        id=f"DRV{idx:04d}",
        name=name,
        phone=f"138{random.randint(10000000, 99999999)}",
        tier=tier,
        on_time_rate=round(on_time_rate, 2),
        cancel_rate=round(cancel_rate, 3),
        frequent_routes=frequent_routes,
        credit_score=random.randint(60, 95),
        total_orders=total_orders,
        completed_orders=int(total_orders * (1 - cancel_rate))
    )


def generate_vehicle(idx: int, location: tuple = None) -> Vehicle:
    """生成车辆"""
    if location is None:
        # 随机分布在各场站附近
        station = random.choice(STATIONS)
        location = (
            station.location[0] + random.uniform(-0.05, 0.05),
            station.location[1] + random.uniform(-0.05, 0.05)
        )

    driver = generate_driver_profile(idx)
    vehicle_type = random.choice(VEHICLE_TYPES)

    return Vehicle(
        id=f"VEH{idx:04d}",
        plate_number=f"闽{random.choice(['A', 'D', 'E'])}{random.randint(10000, 99999)}",
        vehicle_type=vehicle_type,
        capacity_ton=random.choice([25, 30, 32, 35]),
        current_location=location,
        driver=driver,
        is_agreement_fleet=random.random() < 0.3,
        last_position_update=datetime.now() - timedelta(seconds=random.randint(0, 60))
    )


def generate_time_window(base_time: datetime, hours_range: tuple = (2, 6)) -> TimeWindow:
    """生成时间窗"""
    start = base_time + timedelta(hours=random.randint(0, 12))
    duration = random.randint(hours_range[0], hours_range[1])
    end = start + timedelta(hours=duration)
    return TimeWindow(start, end)


def generate_order(idx: int, pickup_station: Station = None,
                   delivery_station: Station = None) -> Order:
    """生成运单"""
    if pickup_station is None:
        pickup_station = random.choice(STATIONS)
    if delivery_station is None:
        # 确保卸货点不等于提货点
        available = [s for s in STATIONS if s.id != pickup_station.id]
        delivery_station = random.choice(available)

    base_time = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)

    pickup_window = generate_time_window(base_time, (1, 3))
    delivery_window = TimeWindow(
        pickup_window.start + timedelta(hours=random.randint(4, 12)),
        pickup_window.start + timedelta(hours=random.randint(12, 24))
    )

    # 估算距离
    dist = calculate_distance(pickup_station.location, delivery_station.location)

    pickup = Waypoint(
        station_id=pickup_station.id,
        station_name=pickup_station.name,
        location=pickup_station.location,
        time_window=pickup_window,
        cargo_type=random.choice(CARGO_TYPES),
        vehicle_type_required=random.choice(VEHICLE_TYPES),
        weight_ton=random.uniform(20, 35)
    )

    delivery = Waypoint(
        station_id=delivery_station.id,
        station_name=delivery_station.name,
        location=delivery_station.location,
        time_window=delivery_window,
        cargo_type=pickup.cargo_type,
        vehicle_type_required=pickup.vehicle_type_required,
        weight_ton=pickup.weight_ton
    )

    # 司机报价（在合理范围内随机）
    base_price = dist * random.uniform(0.8, 1.2)
    estimated_price = round(base_price * random.uniform(0.9, 1.3), 2)

    return Order(
        id=f"ORD{idx:06d}",
        pickup=pickup,
        delivery=delivery,
        distance_km=round(dist, 1),
        cargo_type=pickup.cargo_type,
        vehicle_type=pickup.vehicle_type_required,
        status=OrderStatus.PENDING,
        created_at=datetime.now(),
        estimated_price=estimated_price
    )


def calculate_distance(loc1: tuple, loc2: tuple) -> float:
    """计算两点间距离（km）"""
    import math
    lat1, lng1 = loc1
    lat2, lng2 = loc2
    # Haversine公式简化版
    dlat = (lat2 - lat1) * 111
    dlng = (lng2 - lng1) * 111 * math.cos(math.radians((lat1 + lat2) / 2))
    return math.sqrt(dlat ** 2 + dlng ** 2)


def generate_historical_prices(days: int = 30) -> dict:
    """生成历史成交价格数据"""
    prices = {}

    for station1 in STATIONS:
        for station2 in STATIONS:
            if station1.id == station2.id:
                continue

            route_key = f"{station1.id}-{station2.id}"
            dist = calculate_distance(station1.location, station2.location)
            base_price = dist * random.uniform(0.7, 1.0)

            # 生成价格序列
            route_prices = []
            for _ in range(random.randint(10, 50)):
                price = base_price * random.uniform(0.85, 1.15)
                route_prices.append(round(price, 2))

            prices[route_key] = {
                "prices": route_prices,
                "route_name": f"{station1.name} -> {station2.name}",
                "distance_km": round(dist, 1),
                "sample_count": len(route_prices)
            }

    return prices


def generate_price_reference(station1_id: str, station2_id: str,
                             historical_data: dict) -> PriceReference:
    """生成运价参考"""
    route_key = f"{station1_id}-{station2_id}"

    if route_key not in historical_data:
        # 尝试反向
        route_key = f"{station2_id}-{station1_id}"

    if route_key not in historical_data:
        return PriceReference(
            route_id=route_key,
            route_name="未知线路",
            reference_range=(0, 0),
            median_price=0,
            sample_count=0,
            sample_window_days=30,
            is_sample_insufficient=True
        )

    data = historical_data[route_key]
    prices = sorted(data["prices"])
    n = len(prices)

    if n < 5:
        return PriceReference(
            route_id=route_key,
            route_name=data["route_name"],
            reference_range=(min(prices), max(prices)),
            median_price=prices[n // 2],
            sample_count=n,
            sample_window_days=30,
            is_sample_insufficient=True
        )

    # 计算分位数
    q1_idx = int(n * 0.25)
    q3_idx = int(n * 0.75)
    median_idx = n // 2

    lower = prices[q1_idx] * 0.95  # 稍微放宽
    upper = prices[q3_idx] * 1.05

    return PriceReference(
        route_id=route_key,
        route_name=data["route_name"],
        reference_range=(round(lower, 2), round(upper, 2)),
        median_price=prices[median_idx],
        sample_count=n,
        sample_window_days=30,
        confidence="高" if n >= 20 else "中"
    )


class MockDataGenerator:
    """Mock数据生成器主类"""

    def __init__(self):
        self.stations = STATIONS.copy()
        self.vehicles = []
        self.orders = []
        self.historical_prices = generate_historical_prices()
        self._generate_initial_data()

    def _generate_initial_data(self):
        """生成初始数据"""
        # 生成车辆
        for i in range(50):
            self.vehicles.append(generate_vehicle(i))

        # 生成待排运单
        for i in range(10):
            self.orders.append(generate_order(i))

    def get_stations(self):
        return self.stations

    def get_vehicles(self):
        return self.vehicles

    def get_orders(self):
        return self.orders

    def get_vehicle(self, vehicle_id: str):
        for v in self.vehicles:
            if v.id == vehicle_id:
                return v
        return None

    def get_order(self, order_id: str):
        for o in self.orders:
            if o.id == order_id:
                return o
        return None

    def add_new_order(self):
        """模拟新订单到达"""
        order = generate_order(len(self.orders) + 100)
        self.orders.append(order)
        return order

    def get_price_reference(self, pickup_station_id: str,
                            delivery_station_id: str) -> PriceReference:
        return generate_price_reference(
            pickup_station_id,
            delivery_station_id,
            self.historical_prices
        )


# 全局单例
_mock_generator = None


def get_mock_data() -> MockDataGenerator:
    global _mock_generator
    if _mock_generator is None:
        _mock_generator = MockDataGenerator()
    return _mock_generator