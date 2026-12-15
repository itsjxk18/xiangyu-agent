"""
人工反馈与学习服务
对应PRD FR6 - 人工反馈与学习
"""
import uuid
from datetime import datetime
from typing import List, Dict, Optional
from backend.models.data_models import OverrideRecord, SchedulePlan


class FeedbackService:
    """人工反馈与学习服务"""

    # 覆写理由类别（FR6-R2）
    REASON_CATEGORIES = [
        "价格原因",
        "司机指定",
        "客户要求",
        "场站协调",
        "临时运力变化",
        "其他"
    ]

    def __init__(self):
        self._overrides: Dict[str, OverrideRecord] = {}
        self._adoption_stats: Dict[str, List[bool]] = {}  # plan_id -> [adopted, ...]

    def record_override(self, plan_id: str, operator_id: str,
                        original_assignments: List,
                        modified_assignments: List,
                        reason_category: str,
                        reason_detail: str = "") -> OverrideRecord:
        """
        记录覆写（FR6-R1, FR6-R2）

        Args:
            plan_id: 方案ID
            operator_id: 操作人ID
            original_assignments: 原始指派
            modified_assignments: 修改后指派
            reason_category: 理由类别
            reason_detail: 理由详情（选择"其他"时必填）

        Returns:
            OverrideRecord: 覆写记录
        """
        if reason_category == "其他" and not reason_detail:
            raise ValueError("选择'其他'时必须填写说明")

        record = OverrideRecord(
            id=f"OVR{uuid.uuid4().hex[:8].upper()}",
            plan_id=plan_id,
            operator_id=operator_id,
            original_assignments=original_assignments,
            modified_assignments=modified_assignments,
            reason_category=reason_category,
            reason_detail=reason_detail,
            created_at=datetime.now()
        )

        self._overrides[record.id] = record
        return record

    def record_adoption(self, plan_id: str, is_adopted: bool):
        """记录方案采纳情况"""
        if plan_id not in self._adoption_stats:
            self._adoption_stats[plan_id] = []
        self._adoption_stats[plan_id].append(is_adopted)

    def get_override(self, override_id: str) -> Optional[OverrideRecord]:
        return self._overrides.get(override_id)

    def get_overrides_by_plan(self, plan_id: str) -> List[OverrideRecord]:
        """获取某方案的所有覆写记录"""
        return [r for r in self._overrides.values() if r.plan_id == plan_id]

    def get_adoption_rate(self, plan_id: str = None) -> float:
        """获取采纳率"""
        if plan_id:
            records = self._adoption_stats.get(plan_id, [])
        else:
            records = [r for stats in self._adoption_stats.values() for r in stats]

        if not records:
            return 0.0

        return sum(records) / len(records)

    def get_reason_distribution(self) -> Dict[str, int]:
        """获取覆写理由分布（FR6-R6）"""
        distribution = {cat: 0 for cat in self.REASON_CATEGORIES}

        for record in self._overrides.values():
            if record.reason_category in distribution:
                distribution[record.reason_category] += 1

        return distribution

    def get_weekly_summary(self) -> Dict:
        """获取周汇总（FR6-R6）"""
        return {
            "total_overrides": len(self._overrides),
            "adoption_rate": self.get_adoption_rate(),
            "reason_distribution": self.get_reason_distribution(),
            "recent_overrides": [
                {
                    "id": r.id,
                    "plan_id": r.plan_id,
                    "reason": r.reason_category,
                    "time": r.created_at.strftime("%m-%d %H:%M")
                }
                for r in list(self._overrides.values())[-10:]
            ]
        }


# 全局单例
_feedback_service = None


def get_feedback_service() -> FeedbackService:
    global _feedback_service
    if _feedback_service is None:
        _feedback_service = FeedbackService()
    return _feedback_service