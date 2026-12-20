# 象屿智运车货匹配智能体

## 项目简介

基于PRD文档设计的公路车货匹配智能体，实现多运单联合排程、运价参考、异常联动等核心功能。

## 技术栈

- **前端**: Streamlit
- **后端**: Python
- **数据**: Mock数据模拟

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 运行应用
streamlit run app.py
```

## 项目结构

```
xiangyu_agent/
├── app.py                 # Streamlit主界面
├── requirements.txt       # 依赖列表
├── backend/
│   ├── models/
│   │   └── data_models.py # 数据模型
│   ├── services/
│   │   ├── data_layer.py      # 数据与知识层
│   │   ├── price_service.py   # 运价参考服务
│   │   ├── anomaly_service.py # 异常识别服务
│   │   ├── capacity_service.py # 运力运营服务
│   │   └── feedback_service.py # 反馈学习服务
│   ├── algorithms/
│   │   └── scheduling.py      # 组合排程算法
│   └── mock_data.py           # Mock数据生成
└── pages/                 # 多页面（预留）
```

## 功能模块

| 模块 | 功能 |
|------|------|
| 调度工作台 | 运单查看、方案采纳、覆写 |
| 组合排程 | 多运单联合排程、主方案/备选方案 |
| 异常监控 | 在途异常识别、分级处置 |
| 运价分析 | 历史价格统计、偏离检查 |
| 反馈统计 | 采纳率、覆写理由分布 |
| 系统架构 | 五层架构展示 |

## 对应PRD功能点

- FR1: 状态汇聚与特征准备
- FR2: 组合排程（核心）
- FR3: 运价参考
- FR4: 异常识别与联动
- FR5: 回程组织与运力运营
- FR6: 人工反馈与学习
- FR7: 交互协同
