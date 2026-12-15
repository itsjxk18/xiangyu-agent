"""
运价参考服务
对应PRD FR3 - 运价参考功能
实现：历史价格统计、参考区间生成、偏离标记
"""
import uuid
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from backend.models.data_models import PriceReference, Order
from backend.mock_data import get_mock_data


class PriceReferenceService:
    """运价参考服务"""

    def __init__(self):
        self.mock_data = get_mock_data()

    def get_reference(self, pickup_station_id: str,
                      delivery_station_id: str,
                      capacity_tension: str = "正常") -> PriceReference:
        """
        获取线路运价参考

        Args:
            pickup_station_id: 提货场站ID
            delivery_station_id: 卸货场站ID
            capacity_tension: 运力紧张度（影响价格容忍度）

        Returns:
            PriceReference: 运价参考
        """
        ref = self.mock_data.get_price_reference(
            pickup_station_id,
            delivery_station_id
        )

        # 根据运力紧张度调整区间（FR3-R3）
        if capacity_tension == "紧张":
            # 放宽上浮容忍度
            lower, upper = ref.reference_range
            ref.reference_range = (lower * 0.95, upper * 1.15)
        elif capacity_tension == "宽松":
            # 收紧区间
            lower, upper = ref.reference_range
            ref.reference_range = (lower * 1.05, upper * 0.95)

        return ref

    def check_price_deviation(self, price: float,
                              reference: PriceReference) -> Tuple[bool, str, str]:
        """
        检查报价是否偏离（FR3-R4）

        Args:
            price: 报价
            reference: 运价参考

        Returns:
            (是否偏离, 偏离程度, 判定说明)
        """
        if reference.is_sample_insufficient:
            return False, "", "样本不足，无法判断"

        lower, upper = reference.reference_range

        if price > upper:
            deviation = (price - upper) / upper
            if deviation <= 0.2:
                level = "轻微偏离"
                desc = self._generate_deviation_desc(price, reference, "high", deviation)
            else:
                level = "明显偏离"
                desc = self._generate_deviation_desc(price, reference, "high", deviation)
            return True, level, desc

        elif price < lower:
            deviation = (lower - price) / lower
            if deviation <= 0.2:
                level = "轻微偏离"
                desc = self._generate_deviation_desc(price, reference, "low", deviation)
            else:
                level = "明显偏离"
                desc = self._generate_deviation_desc(price, reference, "low", deviation)
            return True, level, desc

        return False, "", "报价在合理区间内"

    def _generate_deviation_desc(self, price: float, reference: PriceReference,
                                  direction: str, deviation: float) -> str:
        """生成偏离判定说明（FR3-R5）"""
        window_desc = f"近{reference.sample_window_days}日"

        if direction == "high":
            return (
                f"该线路{window_desc}成交价中位数为{reference.median_price:.0f}元，"
                f"本次报价{price:.0f}元高于区间上限约{deviation*100:.0f}%，"
                f"处于近期价格上沿，标记为偏离。"
            )
        else:
            return (
                f"该线路{window_desc}成交价中位数为{reference.median_price:.0f}元，"
                f"本次报价{price:.0f}元低于区间下限约{deviation*100:.0f}%，"
                f"可能影响承运意愿，标记为偏离。"
            )

    def batch_check_orders(self, orders: List[Order],
                           capacity_tension: str = "正常") -> Dict[str, Dict]:
        """
        批量检查运单报价

        Returns:
            {order_id: {reference, is_deviated, deviation_level, description}}
        """
        results = {}

        for order in orders:
            ref = self.get_reference(
                order.pickup.station_id,
                order.delivery.station_id,
                capacity_tension
            )

            if order.estimated_price:
                is_deviated, level, desc = self.check_price_deviation(
                    order.estimated_price, ref
                )
            else:
                is_deviated, level, desc = False, "", "无报价"

            results[order.id] = {
                "reference": ref,
                "estimated_price": order.estimated_price,
                "is_deviated": is_deviated,
                "deviation_level": level,
                "description": desc
            }

        return results

    def get_price_statistics(self, route_key: str) -> Dict:
        """获取线路价格统计"""
        if route_key in self.mock_data.historical_prices:
            data = self.mock_data.historical_prices[route_key]
            prices = data["prices"]

            return {
                "route_name": data["route_name"],
                "distance_km": data["distance_km"],
                "sample_count": len(prices),
                "min_price": min(prices),
                "max_price": max(prices),
                "avg_price": sum(prices) / len(prices),
                "median_price": sorted(prices)[len(prices) // 2],
                "std_price": (sum((p - sum(prices)/len(prices))**2 for p in prices) / len(prices)) ** 0.5
            }

        return {}


# 全局单例
_price_service = None


def get_price_service() -> PriceReferenceService:
    global _price_service
    if _price_service is None:
        _price_service = PriceReferenceService()
    return _price_service