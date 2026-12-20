"""
大模型服务封装
学校内部大模型API调用（支持降级为模拟解析，用于公网演示）

密钥通过环境变量或 Streamlit Secrets 注入，不再写入代码：
  - 环境变量: XIANGYU_API_BASE / XIANGYU_API_KEY
  - Streamlit Secrets: .streamlit/secrets.toml 中同名键
"""
import os
import re
import requests
import json
import time
from typing import Dict, List, Optional, Tuple


# 降级模拟数据用的词表（与真实 API 的提示词保持一致）
MOCK_STATIONS = [
    "厦门象屿码头", "厦门海沧港区", "漳州招商局码头",
    "泉州石狮港", "泉州湄洲湾港", "福州马尾港", "莆田秀屿港",
]
MOCK_CARGO_TYPES = ["钢材", "煤炭", "矿石", "粮食", "化工品", "建材", "木材"]
MOCK_VEHICLE_TYPES = ["9.6米", "13米", "17.5米"]


class LLMService:
    """大模型服务（API不可用时自动降级为模拟结果）"""

    DEFAULT_MODEL = "DeepSeek-V4-Flash-0731-NVFP4"

    # 可用模型列表
    AVAILABLE_MODELS = [
        "DeepSeek-V4-Flash-0731-NVFP4",
        "Inkling-2-Mini",
        "Seba-mode",
        "kimi-k3.1-pro"
    ]

    def __init__(self):
        self.api_base, self.api_key = self._load_config()
        self.model = self.DEFAULT_MODEL

    @staticmethod
    def _load_config() -> Tuple[str, str]:
        """从环境变量 / Streamlit Secrets 读取API配置"""
        base = os.environ.get("XIANGYU_API_BASE", "")
        key = os.environ.get("XIANGYU_API_KEY", "")
        if not base or not key:
            try:
                import streamlit as st
                base = base or st.secrets.get("XIANGYU_API_BASE", "")
                key = key or st.secrets.get("XIANGYU_API_KEY", "")
            except Exception:
                pass  # 本地未配置 secrets 时静默跳过
        return base, key

    @property
    def api_configured(self) -> bool:
        """是否已配置API（未配置时所有AI功能走模拟降级）"""
        return bool(self.api_base and self.api_key)

    def test_connection(self) -> Tuple[bool, str, float]:
        """
        测试API连接

        Returns:
            (是否成功, 消息, 响应时间秒)
        """
        if not self.api_configured:
            return False, "未配置AI API（当前使用模拟演示数据）", 0.0

        start_time = time.time()
        try:
            response = requests.post(
                f"{self.api_base}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": "你好"}],
                    "max_tokens": 10,
                    "timeout": 10
                },
                timeout=15
            )
            elapsed = time.time() - start_time

            if response.status_code == 200:
                return True, f"连接成功，响应时间 {elapsed:.2f}秒", elapsed
            else:
                return False, f"API返回错误: {response.status_code}", elapsed

        except requests.exceptions.Timeout:
            elapsed = time.time() - start_time
            return False, f"连接超时（{elapsed:.1f}秒）", elapsed
        except requests.exceptions.ConnectionError:
            elapsed = time.time() - start_time
            return False, "无法连接到服务器，请检查网络", elapsed
        except Exception as e:
            elapsed = time.time() - start_time
            return False, f"连接异常: {str(e)[:100]}", elapsed

    def get_models(self) -> List[str]:
        """获取可用模型列表"""
        return self.AVAILABLE_MODELS

    def chat(self, prompt: str, system_prompt: str = None,
             model: str = None, max_tokens: int = 500,
             temperature: float = 0.7) -> Dict:
        """
        发送聊天请求

        Args:
            prompt: 用户输入
            system_prompt: 系统提示
            model: 模型名称
            max_tokens: 最大token数
            temperature: 温度参数

        Returns:
            {"success": bool, "content": str, "error": str}
        """
        model = model or self.model

        if not self.api_configured:
            return {"success": False, "content": None,
                    "error": "未配置AI API，将使用模拟演示数据"}

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = requests.post(
                f"{self.api_base}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature
                },
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return {"success": True, "content": content, "error": None}
            else:
                return {
                    "success": False,
                    "content": None,
                    "error": f"API错误 {response.status_code}: {response.text[:200]}"
                }

        except requests.exceptions.Timeout:
            return {"success": False, "content": None, "error": "请求超时"}
        except Exception as e:
            return {"success": False, "content": None, "error": str(e)}

    @staticmethod
    def _mock_parse_order(text: str) -> Dict:
        """
        降级模拟解析：用关键词规则从文本提取订单字段（无需联网）
        """
        stations = [s for s in MOCK_STATIONS if s in text]
        pickup_station = stations[0] if stations else None
        delivery_station = stations[1] if len(stations) > 1 else None

        cargo_type = next((c for c in MOCK_CARGO_TYPES if c in text), None)

        vehicle_match = re.search(r"(9\.6|13|17\.5)\s*米", text)
        vehicle_type = f"{vehicle_match.group(1)}米" if vehicle_match else None

        weight_match = re.search(r"(\d+(?:\.\d+)?)\s*吨", text)
        weight_ton = float(weight_match.group(1)) if weight_match else None

        time_match = re.search(r"(明天|后天|今天|下周[一二三四五六日天])[^，。]*?(上午|下午|晚上)?", text)
        pickup_time = "".join(t for t in (time_match.groups() if time_match else []) if t) or None

        return {
            "pickup_station": pickup_station,
            "delivery_station": delivery_station,
            "cargo_type": cargo_type,
            "vehicle_type": vehicle_type,
            "weight_ton": weight_ton,
            "pickup_time": pickup_time,
            "delivery_time": None,
        }

    def parse_natural_language_order(self, text: str) -> Dict:
        """
        解析自然语言订单

        真实AI不可用时自动降级为关键词模拟解析（返回 mock=True 标记）。

        Args:
            text: 自然语言描述

        Returns:
            解析后的结构化订单数据
        """
        system_prompt = """你是一个物流订单解析助手。请从用户的自然语言描述中提取订单信息，返回JSON格式。

需要提取的字段：
- pickup_station: 提货场站名称
- delivery_station: 卸货场站名称
- cargo_type: 货物类型（钢材/煤炭/矿石/粮食/化工品/建材/木材）
- vehicle_type: 车型要求（9.6米/13米/17.5米）
- weight_ton: 重量（吨）
- pickup_time: 提货时间（如"明天上午"、"后天下午"）
- delivery_time: 卸货时间要求

场站列表：厦门象屿码头、厦门海沧港区、漳州招商局码头、泉州石狮港、泉州湄洲湾港、福州马尾港、莆田秀屿港

只返回JSON，不要其他内容。如果信息不完整，用null表示缺失字段。"""

        result = self.chat(
            prompt=text,
            system_prompt=system_prompt,
            max_tokens=300,
            temperature=0.3
        )

        if result["success"]:
            try:
                # 尝试提取JSON
                content = result["content"]
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0]
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0]

                order_data = json.loads(content.strip())
                return {"success": True, "data": order_data, "error": None, "mock": False}
            except json.JSONDecodeError:
                return {
                    "success": True,
                    "data": self._mock_parse_order(text),
                    "error": None,
                    "mock": True,
                }
        else:
            # AI不可用 → 降级为模拟解析
            return {
                "success": True,
                "data": self._mock_parse_order(text),
                "error": result.get("error"),
                "mock": True,
            }

    def analyze_crisis(self, crisis_info: Dict) -> Dict:
        """
        分析危机场景并给出处理建议

        Args:
            crisis_info: 危机信息

        Returns:
            AI分析结果
        """
        system_prompt = """你是物流调度专家。请分析以下运输危机场景，给出简洁的处理建议。

要求：
1. 判断危机严重程度
2. 给出2-3条具体处理建议
3. 回答控制在150字以内"""

        prompt = f"""危机场景：
- 类型：{crisis_info.get('type', '未知')}
- 描述：{crisis_info.get('description', '')}
- 影响运单：{crisis_info.get('affected_orders', [])}
- 当前状态：{crisis_info.get('status', '')}

请给出处理建议："""

        result = self.chat(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=200,
            temperature=0.5
        )

        if result["success"]:
            result["mock"] = False
            return result

        # AI不可用 → 降级为模拟分析
        order_desc = "、".join(crisis_info.get("affected_orders", [])) or "暂无"
        mock_content = (
            f"【模拟分析】危机类型：{crisis_info.get('type', '未知')}，"
            f"影响运单：{order_desc}。建议：1) 立即通知受影响运单的司机确认现场情况；"
            f"2) 评估是否需要局部重排，从备选方案调拨空闲运力；"
            f"3) 向调度员推送预警并持续跟踪异常升级情况。"
        )
        return {"success": True, "content": mock_content, "error": result.get("error"), "mock": True}

    def generate_scheduling_advice(self, context: Dict) -> Dict:
        """
        生成排程建议

        Args:
            context: 排程上下文

        Returns:
            AI建议
        """
        system_prompt = """你是物流排程专家。根据提供的信息，给出简短的排程建议。

回答控制在100字以内，只给出核心建议。"""

        prompt = f"""排程信息：
- 待排运单数：{context.get('order_count', 0)}
- 可用车辆数：{context.get('vehicle_count', 0)}
- 运力紧张度：{context.get('capacity_tension', '正常')}
- 特殊要求：{context.get('special_requirements', '无')}

请给出排程建议："""

        return self.chat(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=150,
            temperature=0.5
        )


# 全局单例
_llm_service = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service