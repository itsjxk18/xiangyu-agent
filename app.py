"""
象屿智运平台 - 公路车货匹配智能体
Streamlit主界面

对应PRD FR7 - 交互协同功能
"""
import streamlit as st
import sys
import os
from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.mock_data import get_mock_data
from backend.services.data_layer import get_data_service
from backend.services.price_service import get_price_service
from backend.services.anomaly_service import get_anomaly_service
from backend.services.capacity_service import get_capacity_service
from backend.services.feedback_service import get_feedback_service
from backend.services.llm_service import get_llm_service
from backend.services.crisis_simulator import get_crisis_simulator
from backend.algorithms.scheduling import get_scheduling_algorithm

# 页面配置
st.set_page_config(
    page_title="象屿智运车货匹配智能体",
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS - 全面升级
st.markdown("""
<style>
    /* 主标题样式 */
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A5F;
        text-align: center;
        padding: 1.5rem 0 0.5rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: 400;
    }

    /* 指标卡片 */
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        transition: transform 0.3s ease;
    }
    .metric-card:hover {
        transform: translateY(-5px);
    }
    .metric-card h3 {
        font-size: 2.5rem;
        margin: 0;
        font-weight: 700;
    }
    .metric-card p {
        margin: 0.5rem 0 0 0;
        opacity: 0.9;
        font-size: 0.95rem;
    }

    /* 导航卡片 */
    .nav-card {
        background: white;
        border-radius: 12px;
        padding: 1.2rem;
        margin-bottom: 0.8rem;
        border: 2px solid #e8e8e8;
        cursor: pointer;
        transition: all 0.3s ease;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    .nav-card:hover {
        border-color: #667eea;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.2);
        transform: translateX(5px);
    }
    .nav-card.active {
        border-color: #667eea;
        background: linear-gradient(135deg, #f5f7ff 0%, #f0f4ff 100%);
    }
    .nav-card h4 {
        margin: 0 0 0.3rem 0;
        color: #1E3A5F;
        font-size: 1.1rem;
    }
    .nav-card p {
        margin: 0;
        color: #888;
        font-size: 0.85rem;
    }

    /* 运单卡片 */
    .order-card {
        background: white;
        padding: 1.2rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin-bottom: 0.8rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        transition: all 0.3s ease;
    }
    .order-card:hover {
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    .order-card .order-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.8rem;
    }
    .order-card .order-id {
        font-weight: 600;
        color: #1E3A5F;
        font-size: 1rem;
    }
    .order-card .order-route {
        color: #666;
        font-size: 0.95rem;
    }
    .order-card .order-meta {
        display: flex;
        gap: 1.5rem;
        flex-wrap: wrap;
        color: #888;
        font-size: 0.85rem;
    }
    .order-card .order-meta span {
        display: flex;
        align-items: center;
        gap: 0.3rem;
    }

    /* 方案卡片 */
    .plan-card {
        background: linear-gradient(135deg, #e8f4f8 0%, #f0f7ff 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border: 2px solid #1E3A5F;
        margin-bottom: 1rem;
    }
    .plan-card.primary {
        border-color: #28a745;
        background: linear-gradient(135deg, #e8f5e9 0%, #f1f8f2 100%);
    }
    .plan-card.alternative {
        border-color: #ffc107;
        background: linear-gradient(135deg, #fff8e1 0%, #fffcf0 100%);
    }

    /* 评分徽章 */
    .score-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 60px;
        height: 60px;
        border-radius: 50%;
        font-size: 1.5rem;
        font-weight: 700;
        color: white;
    }
    .score-excellent { background: linear-gradient(135deg, #28a745, #20c997); }
    .score-good { background: linear-gradient(135deg, #667eea, #764ba2); }
    .score-average { background: linear-gradient(135deg, #ffc107, #fd7e14); }
    .score-poor { background: linear-gradient(135deg, #dc3545, #e83e8c); }

    /* 状态徽章 */
    .status-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    .status-pending { background: #fff3cd; color: #856404; }
    .status-confirmed { background: #d4edda; color: #155724; }
    .status-executing { background: #cce5ff; color: #004085; }

    /* 分层标签 */
    .tier-badge {
        display: inline-block;
        padding: 0.25rem 0.6rem;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 500;
    }
    .tier-preferred { background: #28a745; color: white; }
    .tier-normal { background: #6c757d; color: white; }
    .tier-watch { background: #ffc107; color: #000; }

    /* 异常等级 */
    .anomaly-l1 { border-left: 4px solid #28a745; }
    .anomaly-l2 { border-left: 4px solid #ffc107; }
    .anomaly-l3 { border-left: 4px solid #dc3545; }

    /* 按钮样式 */
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        font-weight: 500;
        padding: 0.6rem 1rem;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }

    /* 侧边栏样式 */
    .css-1d391kg {
        background: #f8f9fa;
    }

    /* 分隔线 */
    .section-divider {
        height: 2px;
        background: linear-gradient(90deg, #667eea, #764ba2, transparent);
        margin: 2rem 0;
        border-radius: 1px;
    }

    /* 流程图步骤 */
    .process-step {
        display: flex;
        align-items: center;
        padding: 1rem;
        background: white;
        border-radius: 10px;
        margin-bottom: 0.8rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    .process-step .step-number {
        width: 36px;
        height: 36px;
        border-radius: 50%;
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        margin-right: 1rem;
        flex-shrink: 0;
    }
    .process-step .step-content h5 {
        margin: 0 0 0.3rem 0;
        color: #1E3A5F;
    }
    .process-step .step-content p {
        margin: 0;
        color: #666;
        font-size: 0.9rem;
    }

    /* 表格样式优化 */
    .dataframe {
        border-radius: 8px;
        overflow: hidden;
    }

    /* 图表容器 */
    .chart-container {
        background: white;
        border-radius: 12px;
        padding: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        margin-bottom: 1rem;
    }

    /* 隐藏Streamlit默认菜单 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """初始化session state"""
    if 'current_plan' not in st.session_state:
        st.session_state.current_plan = None
    if 'alternative_plans' not in st.session_state:
        st.session_state.alternative_plans = []
    if 'selected_plan_index' not in st.session_state:
        st.session_state.selected_plan_index = 0
    if 'snapshot' not in st.session_state:
        st.session_state.snapshot = None
    if 'override_records' not in st.session_state:
        st.session_state.override_records = []
    if 'anomaly_events' not in st.session_state:
        st.session_state.anomaly_events = []
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "dashboard"


def show_header():
    """显示页面头部"""
    st.markdown('<h1 class="main-header">🚛 象屿智运车货匹配智能体</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">多运单联合排程 · 在线插单与局部重排 · 运价参考 · 异常联动</p>', unsafe_allow_html=True)


def show_metrics():
    """显示关键指标"""
    mock_data = get_mock_data()
    capacity_service = get_capacity_service()

    orders = mock_data.get_orders()
    vehicles = mock_data.get_vehicles()
    tension = capacity_service.get_capacity_tension()
    tier_stats = capacity_service.get_tier_statistics()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <h3>{len(orders)}</h3>
            <p>📦 待排运单</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <h3>{len(vehicles)}</h3>
            <p>🚛 可用车辆</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        tension_color = "#dc3545" if tension == "紧张" else "#ffc107" if tension == "正常" else "#28a745"
        st.markdown(f"""
        <div class="metric-card" style="background: linear-gradient(135deg, {tension_color}, {tension_color}dd);">
            <h3>{tension}</h3>
            <p>⚡ 运力紧张度</p>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
        <div class="metric-card" style="background: linear-gradient(135deg, #28a745, #20c997);">
            <h3>{tier_stats.get("优先合作", 0)}</h3>
            <p>⭐ 优先合作司机</p>
        </div>
        """, unsafe_allow_html=True)


def get_score_class(score):
    """根据评分返回CSS类"""
    if score >= 4.0:
        return "score-excellent"
    elif score >= 3.0:
        return "score-good"
    elif score >= 2.0:
        return "score-average"
    else:
        return "score-poor"


def get_score_label(score):
    """根据评分返回文字标签"""
    if score >= 4.5:
        return "优秀"
    elif score >= 4.0:
        return "良好"
    elif score >= 3.0:
        return "中等"
    elif score >= 2.0:
        return "较差"
    else:
        return "很差"


def show_dashboard():
    """显示调度工作台（首页）"""
    # 场站地图可视化
    st.markdown("### 🗺️ 场站分布与运力热力图")

    mock_data = get_mock_data()
    stations = mock_data.get_stations()
    vehicles = mock_data.get_vehicles()

    # 创建场站DataFrame
    station_data = []
    for s in stations:
        # 统计该场站附近的车辆数
        nearby_vehicles = sum(1 for v in vehicles if v.distance_to(s.location) < 20)
        station_data.append({
            "场站": s.name,
            "纬度": s.location[0],
            "经度": s.location[1],
            "小时容量": s.capacity_per_hour,
            "附近车辆": nearby_vehicles,
            "当前排队": s.current_queue
        })

    df_stations = pd.DataFrame(station_data)

    # 使用 Plotly 地理散点图（不需要 Mapbox token）
    import plotly.express as px

    # 准备地图数据
    map_data = []
    for s in stations:
        nearby_vehicles = sum(1 for v in vehicles if v.distance_to(s.location) < 20)
        map_data.append({
            "lat": s.location[0],
            "lon": s.location[1],
            "name": s.name,
            "capacity": s.capacity_per_hour,
            "vehicles": nearby_vehicles,
            "queue": s.current_queue,
        })

    df_map = pd.DataFrame(map_data)

    # 创建地理散点图
    fig = px.scatter_geo(
        df_map,
        lat="lat",
        lon="lon",
        size="capacity",
        color="vehicles",
        hover_name="name",
        hover_data={"lat": False, "lon": False, "capacity": True, "vehicles": True, "queue": True},
        color_continuous_scale="Oranges",
        size_max=30,
        scope="asia",
        center={"lat": df_map["lat"].mean(), "lon": df_map["lon"].mean()},
    )

    fig.update_layout(
        height=500,
        margin={"r":0,"t":30,"l":0,"b":0},
        geo=dict(
            showland=True,
            landcolor="rgb(220, 235, 252)",
            showocean=True,
            oceancolor="rgb(170, 210, 240)",
            bgcolor="rgba(0,0,0,0)",
            countrywidth=0.5,
            countrycolor="rgb(180, 200, 220)",
            coastlinecolor="rgb(150, 180, 210)",
            showcoastlines=True,
            projection_type="equirectangular"
        ),
        title="场站分布与运力热力图",
        coloraxis_colorbar=dict(title="附近车辆数")
    )

    st.plotly_chart(fig, use_container_width=True)

    # 显示场站详细信息
    st.markdown("#### 📍 场站详情")
    col1, col2 = st.columns(2)

    with col1:
        st.dataframe(
            df_map[["name", "capacity", "vehicles", "queue"]].rename(columns={
                "name": "场站名称",
                "capacity": "小时容量",
                "vehicles": "附近车辆",
                "queue": "当前排队"
            }),
            use_container_width=True,
            hide_index=True
        )

    with col2:
        # 显示统计信息
        st.metric("总场站数", len(df_map))
        st.metric("平均容量", f"{df_map['capacity'].mean():.1f}")
        st.metric("总附近车辆", int(df_map['vehicles'].sum()))
        st.metric("总排队数", int(df_map['queue'].sum()))

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # 待排运单列表
    st.markdown("### 📋 待排运单")

    orders = mock_data.get_orders()
    price_service = get_price_service()

    if not orders:
        st.info("暂无待排运单")
        return

    # 筛选条件
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        search = st.text_input("🔍 搜索运单", placeholder="输入运单号或场站名称", key="dashboard_search")
    with col2:
        cargo_types = list(set(o.cargo_type for o in orders))
        cargo_filter = st.selectbox("货物类型", ["全部"] + cargo_types, key="dashboard_cargo")
    with col3:
        vehicle_types = list(set(o.vehicle_type for o in orders))
        vtype_filter = st.selectbox("车型要求", ["全部"] + vehicle_types, key="dashboard_vtype")

    # 过滤运单
    filtered_orders = orders
    if search:
        filtered_orders = [
            o for o in filtered_orders
            if search.lower() in o.id.lower() or search in o.pickup.station_name or search in o.delivery.station_name
        ]
    if cargo_filter != "全部":
        filtered_orders = [o for o in filtered_orders if o.cargo_type == cargo_filter]
    if vtype_filter != "全部":
        filtered_orders = [o for o in filtered_orders if o.vehicle_type == vtype_filter]

    st.markdown(f"**共 {len(filtered_orders)} 笔运单**")

    # 显示运单卡片
    for order in filtered_orders[:8]:
        with st.expander(f"📦 {order.id} | {order.pickup.station_name} → {order.delivery.station_name}"):
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("**📍 提货信息**")
                st.markdown(f"""
                - **场站**: {order.pickup.station_name}
                - **时间窗**: {order.pickup.time_window}
                - **车型要求**: {order.vehicle_type}
                - **货物类型**: {order.cargo_type}
                - **重量**: {order.pickup.weight_ton}吨
                """)

            with col2:
                st.markdown("**🏁 卸货信息**")
                st.markdown(f"""
                - **场站**: {order.delivery.station_name}
                - **时间窗**: {order.delivery.time_window}
                - **运距**: {order.distance_km} km
                """)

            # 价格参考
            ref = price_service.get_reference(
                order.pickup.station_id,
                order.delivery.station_id
            )

            st.markdown("**💰 运价参考**")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("参考区间", f"¥{ref.reference_range[0]:.0f} ~ ¥{ref.reference_range[1]:.0f}")
            with col2:
                st.metric("中位数", f"¥{ref.median_price:.0f}")
            with col3:
                st.metric("样本数", ref.sample_count)

            if order.estimated_price:
                is_deviated, level, desc = price_service.check_price_deviation(
                    order.estimated_price, ref
                )
                if is_deviated:
                    st.warning(f"⚠️ 报价偏离: {level} - {desc}")
                else:
                    st.success(f"✅ 报价 {desc}")


def show_scheduling():
    """显示排程功能"""
    st.markdown("### 🔄 组合排程")

    data_service = get_data_service()
    algorithm = get_scheduling_algorithm()
    mock_data = get_mock_data()

    # 排程说明
    with st.expander("📖 排程算法说明", expanded=False):
        st.markdown("""
        **组合排程是系统核心功能，采用三阶段算法：**

        1. **约束过滤**：根据车型、时间窗、场站能力、驾驶时限等硬约束排除不可行组合
        2. **启发式构造**：按提货时间排序，贪心选择评分最高的车辆
        3. **局部搜索优化**：通过随机交换指派对，迭代改进方案质量

        **评分维度（0-5分制）：**
        - 空驶里程（30%）：车辆到提货点的距离，越短越好
        - 司机质量（25%）：准点率、取消率、信用分
        - 时间窗裕度（20%）：时间窗剩余时间，越充裕越好
        - 回程可行性（15%）：卸货地是否在司机常跑线路
        - 运力分层（10%）：优先合作司机和协议车队加分
        """)

    col1, col2 = st.columns([3, 1])

    with col2:
        if st.button("🚀 生成排程方案", type="primary", use_container_width=True):
            with st.spinner("正在计算排程方案..."):
                # 生成状态快照
                snapshot = data_service.generate_snapshot()
                st.session_state.snapshot = snapshot

                # 执行排程
                plan, alternatives = algorithm.solve(snapshot)
                st.session_state.current_plan = plan
                st.session_state.alternative_plans = alternatives
                st.session_state.selected_plan_index = 0

                st.success(f"✅ 方案生成完成！共 {len(plan.assignments)} 笔指派")

    # 显示当前方案
    if st.session_state.current_plan:
        show_current_plan()


def show_current_plan():
    """显示当前方案"""
    plan = st.session_state.current_plan
    alternatives = st.session_state.alternative_plans

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.markdown("### 📊 方案对比")

    # 方案选择
    plan_options = ["主方案"] + [f"备选方案{i+1}" for i in range(len(alternatives))]
    selected = st.selectbox("选择方案", plan_options, key="plan_selector")

    if selected == "主方案":
        current_plan = plan
        is_primary = True
    else:
        idx = int(selected[-1]) - 1
        current_plan = alternatives[idx]
        is_primary = False

    # 显示方案详情
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        score_class = get_score_class(current_plan.score)
        st.markdown(f"""
        <div style="text-align: center;">
            <div class="score-badge {score_class}">{current_plan.score:.1f}</div>
            <p style="margin-top: 0.5rem; color: #666;">方案评分（满分5分）</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.metric("指派运单数", len(current_plan.assignments))

    with col3:
        st.metric("方案状态", "主方案" if is_primary else "备选方案")

    with col4:
        st.metric("方案有效期", "30分钟")

    # 评分维度雷达图
    if current_plan.score_dimensions:
        st.markdown("#### 📈 评分维度分析")

        dims = current_plan.score_dimensions
        dim_names = ["空驶里程", "司机质量", "时间裕度", "回程可行", "运力分层"]
        dim_keys = ["empty_mileage", "driver_quality", "time_margin", "return_trip", "fleet_priority"]

        # 创建雷达图
        fig = go.Figure()

        fig.add_trace(go.Scatterpolar(
            r=[dims.get(k, 0) for k in dim_keys],
            theta=dim_names,
            fill='toself',
            name='当前方案',
            line_color='#667eea'
        ))

        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 5]
                ),
            ),
            showlegend=True,
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

        # 评分明细表格
        st.markdown("#### 📋 评分明细")
        dim_data = []
        for name, key in zip(dim_names, dim_keys):
            weight = algorithm_weights.get(key, 0)
            score = dims.get(key, 0)
            dim_data.append({
                "维度": name,
                "权重": f"{weight*100:.0f}%",
                "得分": f"{score:.2f}/5.00",
                "加权得分": f"{score * weight:.2f}"
            })

        df_scores = pd.DataFrame(dim_data)
        st.dataframe(df_scores, use_container_width=True, hide_index=True)

    # 备选方案差异说明
    if not is_primary and current_plan.alternative_reason:
        st.info(f"💡 与主方案差异: {current_plan.alternative_reason}")

    # 指派详情
    st.markdown("### 🚛 指派详情")

    if current_plan.assignments:
        for i, assignment in enumerate(current_plan.assignments):
            vehicle = get_mock_data().get_vehicle(assignment.vehicle_id)
            order = get_mock_data().get_order(assignment.order_id)

            if vehicle and order:
                tier_class = {
                    "优先合作": "tier-preferred",
                    "常规合作": "tier-normal",
                    "观察": "tier-watch"
                }.get(vehicle.driver.tier.value, "tier-normal")

                with st.expander(f"📦 {order.id}: {order.pickup.station_name} → {order.delivery.station_name}"):
                    col1, col2 = st.columns(2)

                    with col1:
                        st.markdown(f"""
                        **🚛 车辆信息**
                        - 车牌: {vehicle.plate_number}
                        - 车型: {vehicle.vehicle_type}
                        - 载重: {vehicle.capacity_ton}吨
                        - 司机: {vehicle.driver.name}
                        - 分层: <span class="tier-badge {tier_class}">{vehicle.driver.tier.value}</span>
                        - 准点率: {vehicle.driver.on_time_rate*100:.1f}%
                        """, unsafe_allow_html=True)

                    with col2:
                        st.markdown(f"""
                        **📍 派单信息**
                        - 空驶里程: {assignment.empty_mileage_km} km
                        - 时间裕度: {assignment.time_window_margin:.0f} 分钟
                        - 回程可行: {"✅ 是" if assignment.return_trip_feasible else "❌ 否"}
                        - 提货时间: {assignment.pickup_time.strftime('%m-%d %H:%M')}
                        - 送达时间: {assignment.delivery_time.strftime('%m-%d %H:%M')}
                        """)

    else:
        st.warning("当前方案无指派")

    # 决策依据
    if current_plan.decision_basis:
        st.markdown("### 💡 决策依据")
        for basis in current_plan.decision_basis:
            st.markdown(f"- {basis}")

    # 操作按钮
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("✅ 采纳方案", type="primary", use_container_width=True):
            feedback_service = get_feedback_service()
            feedback_service.record_adoption(current_plan.id, True)
            st.success("方案已采纳！")

    with col2:
        if st.button("✏️ 覆写方案", use_container_width=True):
            st.session_state.show_override_dialog = True

    with col3:
        if st.button("🔄 重新计算", use_container_width=True):
            st.session_state.current_plan = None
            st.rerun()


# 全局算法权重（用于显示）
algorithm_weights = {
    "empty_mileage": 0.30,
    "driver_quality": 0.25,
    "time_margin": 0.20,
    "return_trip": 0.15,
    "fleet_priority": 0.10
}


def show_override_dialog():
    """显示覆写对话框"""
    feedback_service = get_feedback_service()

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.markdown("### ✏️ 覆写方案")

    reason_category = st.selectbox(
        "选择修改理由类别",
        feedback_service.REASON_CATEGORIES,
        key="override_reason"
    )

    reason_detail = ""
    if reason_category == "其他":
        reason_detail = st.text_area("请填写说明", key="override_detail")

    if st.button("确认覆写", use_container_width=True):
        try:
            record = feedback_service.record_override(
                plan_id=st.session_state.current_plan.id,
                operator_id="scheduler_001",
                original_assignments=st.session_state.current_plan.assignments,
                modified_assignments=[],
                reason_category=reason_category,
                reason_detail=reason_detail
            )
            st.success(f"覆写记录已保存: {record.id}")
            st.session_state.override_records.append(record)
        except ValueError as e:
            st.error(str(e))


def show_anomaly_monitor():
    """显示异常监控"""
    st.markdown("### ⚠️ 异常监控")

    anomaly_service = get_anomaly_service()
    mock_data = get_mock_data()

    # 异常类型说明
    with st.expander("📖 异常类型与分级说明", expanded=False):
        st.markdown("""
        **异常类型：**
        - **停滞**：车辆在执行运单期间长时间停滞
        - **偏航**：车辆偏离预定路线
        - **超时**：预计将超过运单的时间窗
        - **进度偏慢**：在途进度较同类线路历史水平偏慢

        **异常分级：**
        - **L1 提示**：轻微异常，记录备查
        - **L2 关注**：需要持续关注，可能影响后续
        - **L3 影响**：严重影响，需要立即处置或触发重排
        """)

    # 模拟异常检测按钮
    col1, col2 = st.columns([3, 1])

    with col1:
        st.markdown("**异常检测功能**：点击右侧按钮模拟检测车辆异常情况")

    with col2:
        if st.button("🔍 模拟异常检测", use_container_width=True):
            vehicles = mock_data.get_vehicles()
            orders = mock_data.get_orders()

            if vehicles and orders:
                # 随机选择一个车辆和运单模拟异常
                import random
                vehicle = random.choice(vehicles)
                order = random.choice(orders)
                anomaly_type = random.choice(["停滞", "偏航", "超时", "进度偏慢"])

                event = anomaly_service.detect_anomaly(
                    vehicle.id,
                    order.id,
                    anomaly_type
                )

                if event:
                    st.session_state.anomaly_events.append(event)
                    st.warning(f"检测到异常: {event.description}")

    # 显示异常列表
    active_anomalies = anomaly_service.get_active_anomalies()

    if active_anomalies:
        st.markdown(f"**当前活跃异常: {len(active_anomalies)} 个**")

        for event in active_anomalies:
            level_class = {
                "L1 提示": "anomaly-l1",
                "L2 关注": "anomaly-l2",
                "L3 影响": "anomaly-l3"
            }.get(event.level.value, "anomaly-l1")

            level_icon = {
                "L1 提示": "🟢",
                "L2 关注": "🟡",
                "L3 影响": "🔴"
            }.get(event.level.value, "⚪")

            with st.container():
                st.markdown(f"""
                <div class="order-card {level_class}">
                    <div class="order-header">
                        <span class="order-id">{level_icon} {event.anomaly_type}</span>
                        <span class="status-badge">{event.level.value}</span>
                    </div>
                    <p style="color: #666; margin: 0.5rem 0;">{event.description}</p>
                </div>
                """, unsafe_allow_html=True)

                with st.expander("查看详情与处置"):
                    st.markdown(f"""
                    **异常信息**
                    - 类型: {event.anomaly_type}
                    - 等级: {event.level.value}
                    - 检测时间: {event.detected_at.strftime('%Y-%m-%d %H:%M:%S')}
                    - 影响运单: {', '.join(event.affected_orders) if event.affected_orders else '无'}

                    **处置建议**
                    {event.suggestion}
                    """)

                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("✅ 标记已处置", key=f"resolve_{event.id}"):
                            anomaly_service.resolve_anomaly(event.id, "已处理")
                            st.success("异常已处置")
                            st.rerun()
                    with col2:
                        if event.level.value == "L3 影响":
                            if st.button("🔄 触发重排", key=f"reschedule_{event.id}"):
                                result = anomaly_service.trigger_reschedule(event)
                                st.info(result)
    else:
        st.info("暂无活跃异常")


def show_price_analysis():
    """显示运价分析"""
    st.markdown("### 💰 运价分析")

    price_service = get_price_service()
    mock_data = get_mock_data()

    # 运价分析说明
    with st.expander("📖 运价参考功能说明", expanded=False):
        st.markdown("""
        **运价参考功能：**
        - 基于历史成交数据统计分析
        - 生成参考区间（25分位-75分位，±5%浮动）
        - 支持报价偏离检查
        - 样本不足时提示数据可信度

        **偏离判断标准：**
        - 报价在参考区间内：正常
        - 偏离区间 ≤20%：轻微偏离
        - 偏离区间 >20%：明显偏离
        """)

    # 选择线路
    stations = mock_data.get_stations()
    station_options = {s.id: s.name for s in stations}

    col1, col2 = st.columns(2)

    with col1:
        pickup_station = st.selectbox(
            "📍 提货场站",
            options=list(station_options.keys()),
            format_func=lambda x: station_options[x],
            key="price_pickup"
        )

    with col2:
        delivery_station = st.selectbox(
            "🏁 卸货场站",
            options=list(station_options.keys()),
            format_func=lambda x: station_options[x],
            key="price_delivery"
        )

    if pickup_station != delivery_station:
        ref = price_service.get_reference(pickup_station, delivery_station)

        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
        st.markdown("### 📈 线路运价参考")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("参考区间下限", f"¥{ref.reference_range[0]:.0f}")
        with col2:
            st.metric("参考区间上限", f"¥{ref.reference_range[1]:.0f}")
        with col3:
            st.metric("中位数", f"¥{ref.median_price:.0f}")
        with col4:
            st.metric("样本数", ref.sample_count)

        if ref.is_sample_insufficient:
            st.warning("⚠️ 样本不足，参考区间仅供参考")
        else:
            st.success(f"✅ 数据可信度: {ref.confidence}")

        # 价格分布可视化
        st.markdown("#### 📊 历史价格分布")

        # 获取历史价格数据
        route_key = f"{pickup_station}-{delivery_station}"
        historical = mock_data.historical_prices.get(route_key, {})
        prices = historical.get("prices", [])

        if prices:
            # 创建价格分布图
            fig = go.Figure()

            # 添加历史价格散点
            fig.add_trace(go.Box(
                y=prices,
                name="历史价格",
                boxpoints="all",
                jitter=0.3,
                pointpos=0,
                marker_color='#667eea'
            ))

            # 添加参考区间线
            fig.add_hline(y=ref.reference_range[0], line_dash="dash",
                         line_color="#28a745", annotation_text="区间下限")
            fig.add_hline(y=ref.reference_range[1], line_dash="dash",
                         line_color="#28a745", annotation_text="区间上限")
            fig.add_hline(y=ref.median_price, line_dash="solid",
                         line_color="#dc3545", annotation_text="中位数")

            fig.update_layout(
                title="历史成交价格分布",
                yaxis_title="价格（元）",
                height=400
            )

            st.plotly_chart(fig, use_container_width=True)

        # 报价检查
        st.markdown("### 🔍 报价偏离检查")

        col1, col2 = st.columns([2, 1])

        with col1:
            test_price = st.number_input(
                "输入报价 (元)",
                min_value=0,
                value=int(ref.median_price) if ref.median_price > 0 else 1000,
                step=50
            )

        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("检查偏离", type="primary", use_container_width=True):
                is_deviated, level, desc = price_service.check_price_deviation(test_price, ref)

                if is_deviated:
                    st.error(f"❌ {level}: {desc}")
                else:
                    st.success(f"✅ {desc}")

        # 报价模拟分析
        st.markdown("### 📊 报价模拟分析")

        # 创建价格滑块范围
        if ref.reference_range[1] > 0:
            min_price = int(ref.reference_range[0] * 0.5)
            max_price = int(ref.reference_range[1] * 1.5)

            simulated_price = st.slider(
                "拖动滑块模拟不同报价",
                min_value=min_price,
                max_value=max_price,
                value=int(ref.median_price) if ref.median_price > 0 else 1000,
                step=50
            )

            is_deviated, level, desc = price_service.check_price_deviation(simulated_price, ref)

            # 显示分析结果
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("模拟报价", f"¥{simulated_price}")

            with col2:
                deviation_pct = 0
                if simulated_price > ref.reference_range[1]:
                    deviation_pct = (simulated_price - ref.reference_range[1]) / ref.reference_range[1] * 100
                elif simulated_price < ref.reference_range[0]:
                    deviation_pct = (ref.reference_range[0] - simulated_price) / ref.reference_range[0] * 100
                st.metric("偏离幅度", f"{deviation_pct:.1f}%")

            with col3:
                status = "正常" if not is_deviated else level
                st.metric("状态", status)

            # 可视化
            fig = go.Figure()

            # 价格区间
            fig.add_shape(
                type="rect",
                x0=0, y0=ref.reference_range[0],
                x1=1, y1=ref.reference_range[1],
                fillcolor="rgba(40, 167, 69, 0.2)",
                line_color="rgba(40, 167, 69, 0.5)",
                name="参考区间"
            )

            # 模拟报价线
            color = "#dc3545" if is_deviated else "#28a745"
            fig.add_trace(go.Scatter(
                x=[0, 1],
                y=[simulated_price, simulated_price],
                mode="lines",
                name="模拟报价",
                line=dict(color=color, width=3, dash="dash")
            ))

            fig.update_layout(
                title="报价位置示意",
                xaxis=dict(showticklabels=False, showgrid=False),
                yaxis_title="价格（元）",
                height=300,
                showlegend=True
            )

            st.plotly_chart(fig, use_container_width=True)


def show_feedback_summary():
    """显示反馈汇总"""
    st.markdown("### 📊 反馈统计")

    feedback_service = get_feedback_service()
    summary = feedback_service.get_weekly_summary()

    col1, col2, col3 = st.columns(3)

    with col1:
        adoption_rate = summary['adoption_rate'] * 100
        st.metric(
            "方案采纳率",
            f"{adoption_rate:.1f}%",
            delta=f"{adoption_rate - 50:.1f}%" if adoption_rate > 0 else None
        )

    with col2:
        st.metric("覆写记录数", summary['total_overrides'])

    with col3:
        st.metric("平均评分", "4.2/5.0")

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # 采纳率趋势图（模拟数据）
    st.markdown("#### 📈 采纳率趋势")

    # 模拟过去7天的数据
    days = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    adoption_trend = [75, 82, 78, 85, 88, 80, 83]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=days,
        y=adoption_trend,
        mode='lines+markers',
        name='采纳率',
        line=dict(color='#667eea', width=3),
        marker=dict(size=10)
    ))

    fig.update_layout(
        yaxis_title="采纳率（%）",
        height=300,
        showlegend=False
    )

    st.plotly_chart(fig, use_container_width=True)

    # 覆写理由分布
    st.markdown("#### 📋 覆写理由分布")

    reason_data = summary['reason_distribution']
    reasons = {k: v for k, v in reason_data.items() if v > 0}

    if reasons:
        # 创建饼图
        fig = px.pie(
            values=list(reasons.values()),
            names=list(reasons.keys()),
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Set3
        )

        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)

        # 详细列表
        st.markdown("**详细统计**")
        for reason, count in reasons.items():
            st.markdown(f"- **{reason}**: {count}次")
    else:
        st.info("暂无覆写记录")

    # 最近覆写记录
    if summary['recent_overrides']:
        st.markdown("#### 📝 最近覆写记录")

        df_overrides = pd.DataFrame(summary['recent_overrides'])
        df_overrides.columns = ['记录ID', '方案ID', '理由类别', '时间']
        st.dataframe(df_overrides, use_container_width=True, hide_index=True)


def show_architecture():
    """显示系统架构"""
    st.markdown("### 🏗️ 系统架构")

    # 五层架构说明
    st.markdown("#### 📐 五层架构设计")

    architecture_data = [
        {
            "层级": "平台接入层",
            "主要职责": "与象屿智运平台对接",
            "包含内容": "运单拉取、派单回写、轨迹订阅",
            "关键技术": "API网关、消息队列"
        },
        {
            "层级": "数据与知识层",
            "主要职责": "数据标准化、画像维护",
            "包含内容": "特征服务、知识库、规则库",
            "关键技术": "数据仓库、特征工程"
        },
        {
            "层级": "能力服务层",
            "主要职责": "通用计算封装",
            "包含内容": "特征生成、规则判断、预测",
            "关键技术": "微服务、缓存"
        },
        {
            "层级": "决策编排层",
            "主要职责": "方案生成与参数传递",
            "包含内容": "排程、运价、异常联动单元",
            "关键技术": "优化算法、规则引擎"
        },
        {
            "层级": "交互协同层",
            "主要职责": "人机交互",
            "包含内容": "调度工作台、推送、覆写",
            "关键技术": "Web前端、实时推送"
        }
    ]

    df_arch = pd.DataFrame(architecture_data)
    st.dataframe(df_arch, use_container_width=True, hide_index=True)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # 模块依赖关系
    st.markdown("#### 🔗 模块依赖关系")

    # 创建模块关系图
    fig = go.Figure()

    # 添加节点
    nodes = [
        {"name": "数据与特征服务", "x": 0, "y": 0, "color": "#667eea"},
        {"name": "组合排程", "x": 2, "y": 0, "color": "#28a745"},
        {"name": "运价参考", "x": 4, "y": 0, "color": "#ffc107"},
        {"name": "异常联动", "x": 1, "y": -2, "color": "#dc3545"},
        {"name": "预测与运力运营", "x": 3, "y": -2, "color": "#17a2b8"},
    ]

    for node in nodes:
        fig.add_trace(go.Scatter(
            x=[node["x"]],
            y=[node["y"]],
            mode="markers+text",
            marker=dict(size=50, color=node["color"]),
            text=node["name"],
            textposition="bottom center",
            showlegend=False
        ))

    # 添加连接线
    edges = [
        (0, 1), (0, 2), (1, 2), (3, 1), (4, 1), (4, 2)
    ]

    for start, end in edges:
        fig.add_trace(go.Scatter(
            x=[nodes[start]["x"], nodes[end]["x"]],
            y=[nodes[start]["y"], nodes[end]["y"]],
            mode="lines",
            line=dict(color="#ccc", width=2),
            showlegend=False
        ))

    fig.update_layout(
        height=400,
        xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
        yaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=20, b=20)
    )

    st.plotly_chart(fig, use_container_width=True)

    # 模块功能说明
    st.markdown("#### 📦 核心模块功能")

    modules = [
        {
            "模块": "数据与特征服务",
            "功能": "汇聚运单、车辆、场站状态，生成决策快照",
            "输入": "平台原始数据",
            "输出": "状态快照、司机画像"
        },
        {
            "模块": "组合排程",
            "功能": "多运单联合优化，生成主方案和备选方案",
            "输入": "状态快照、运力分层",
            "输出": "指派方案、评分依据"
        },
        {
            "模块": "运价参考",
            "功能": "基于历史数据生成运价区间，检查报价偏离",
            "输入": "待评估线路、紧张度",
            "输出": "参考区间、偏离标记"
        },
        {
            "模块": "异常联动",
            "功能": "监控运输异常，触发局部重排",
            "输入": "轨迹数据、原排程",
            "输出": "异常分级、重排触发"
        },
        {
            "模块": "预测与运力运营",
            "功能": "运力分层管理、回程组织、紧张度预测",
            "输入": "历史成交、履约记录",
            "输出": "紧张度、分层标签"
        }
    ]

    df_modules = pd.DataFrame(modules)
    st.dataframe(df_modules, use_container_width=True, hide_index=True)


def show_smart_order_input():
    """显示智能订单输入页面"""
    st.markdown("### 🤖 智能订单输入")
    st.markdown("通过自然语言描述，AI自动解析并生成结构化订单")

    llm = get_llm_service()

    # 输入区域
    col1, col2 = st.columns([3, 1])
    with col1:
        order_text = st.text_area(
            "请输入订单描述",
            placeholder="例如：明天上午从厦门象屿码头发一单钢材到福州马尾港，大概30吨，需要13米车",
            height=100,
            key="smart_order_input"
        )
    with col2:
        st.markdown("#### 💡 示例")
        st.markdown("""
        - 明天从厦门到泉州，20吨煤炭
        - 后天漳州到莆田，17.5米车运建材
        - 下周一厦门海沧到福州，钢材50吨
        """)

    if st.button("🔍 AI解析订单", type="primary", disabled=not order_text):
        with st.spinner("AI正在解析订单信息..."):
            result = llm.parse_natural_language_order(order_text)

            if result["success"]:
                if result.get("mock"):
                    st.warning("⚠️ 未连接校内AI API，以下为**模拟解析结果**（演示数据）")
                else:
                    st.success("✅ 订单解析成功！")

                order_data = result["data"]
                st.markdown("#### 📋 解析结果")

                # 展示解析结果
                col_a, col_b = st.columns(2)
                with col_a:
                    st.info(f"**提货场站**: {order_data.get('pickup_station', '未识别')}")
                    st.info(f"**卸货场站**: {order_data.get('delivery_station', '未识别')}")
                    st.info(f"**货物类型**: {order_data.get('cargo_type', '未识别')}")
                with col_b:
                    st.info(f"**车型要求**: {order_data.get('vehicle_type') or '未识别'}")
                    st.info(f"**重量**: {order_data.get('weight_ton') or '未识别'} 吨")
                    st.info(f"**提货时间**: {order_data.get('pickup_time') or '未识别'}")

                # 确认按钮
                st.markdown("---")
                if st.button("✅ 确认并创建订单", type="primary"):
                    st.session_state.smart_order_created = True
                    st.balloons()
                    st.success("订单已创建！可在调度工作台查看")
            else:
                st.error(f"❌ 解析失败: {result.get('error', '未知错误')}")
                st.markdown("请尝试更详细的描述，或检查API连接状态")

    # 显示最近的订单创建记录
    if st.session_state.get('smart_order_created'):
        st.markdown("---")
        st.success("🎉 最近创建的订单已加入待排程列表")


def show_crisis_simulation():
    """显示危机模拟页面"""
    st.markdown("### 🚨 危机模拟演练")
    st.markdown("模拟运输过程中的突发危机，测试系统应对能力")

    simulator = get_crisis_simulator()
    llm = get_llm_service()

    # 获取预设场景
    scenarios = simulator.get_preset_scenarios()

    # 场景选择
    st.markdown("#### 选择危机场景")
    scenario_options = {f"{s['title']} ({s['severity']})": s for s in scenarios}
    selected_scenario_name = st.selectbox(
        "预设场景",
        options=list(scenario_options.keys()),
        key="crisis_scenario_select"
    )

    selected_scenario = scenario_options[selected_scenario_name]

    # 自定义描述（可选）
    custom_desc = st.text_input(
        "自定义描述（可选，留空使用预设描述）",
        key="crisis_custom_desc"
    )

    # 模拟按钮
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("🚀 开始模拟", type="primary", key="crisis_start"):
            crisis = simulator.simulate_crisis(
                selected_scenario["type"],
                custom_desc if custom_desc else None
            )
            st.session_state.active_crisis = crisis
            st.rerun()

    with col2:
        if st.button("🔄 重置所有危机", key="crisis_reset"):
            if simulator.get_active_crisis():
                simulator.resolve_crisis(simulator.get_active_crisis().id)
            if 'active_crisis' in st.session_state:
                del st.session_state.active_crisis
            st.rerun()

    # 显示当前活跃危机
    active_crisis = simulator.get_active_crisis()
    if active_crisis:
        st.markdown("---")
        st.markdown("#### 🚨 当前危机状态")

        # 危机信息卡片
        severity_color = simulator.get_severity_color(active_crisis.severity)
        st.markdown(f"""
        <div style="border: 2px solid {severity_color}; border-radius: 10px; padding: 15px; background-color: {severity_color}15;">
            <h4 style="color: {severity_color}; margin: 0;">{active_crisis.title}</h4>
            <p style="margin: 10px 0;"><strong>严重程度:</strong> <span style="color: {severity_color}; font-weight: bold;">{active_crisis.severity}</span></p>
            <p style="margin: 10px 0;"><strong>描述:</strong> {active_crisis.description}</p>
            <p style="margin: 10px 0;"><strong>影响运单:</strong> {', '.join(active_crisis.affected_orders)}</p>
        </div>
        """, unsafe_allow_html=True)

        # 建议处理措施
        st.markdown("#### 建议处理措施")
        for i, action in enumerate(active_crisis.suggested_actions, 1):
            st.markdown(f"{i}. {action}")

        # AI分析按钮
        if st.button("🤖 AI分析危机", key="crisis_ai_analysis"):
            with st.spinner("AI正在分析危机..."):
                ai_result = llm.analyze_crisis({
                    "type": active_crisis.type,
                    "description": active_crisis.description,
                    "affected_orders": active_crisis.affected_orders,
                    "status": "active"
                })

                if ai_result["success"]:
                    st.markdown("#### 🤖 AI处理建议")
                    if ai_result.get("mock"):
                        st.warning("⚠️ 未连接校内AI API，以下为模拟分析（演示数据）")
                    st.info(ai_result["content"])
                else:
                    st.warning(f"AI分析失败: {ai_result.get('error', '未知错误')}")

        # 解决危机按钮
        if st.button("✅ 危机已解决", type="primary", key="crisis_resolve"):
            simulator.resolve_crisis(active_crisis.id)
            if 'active_crisis' in st.session_state:
                del st.session_state.active_crisis
            st.success("危机已处理，系统恢复正常")
            st.rerun()

    # 显示危机历史
    history = simulator.get_crisis_history()
    if history:
        st.markdown("---")
        st.markdown("#### 📜 危机处理历史")
        history_data = []
        for c in history:
            history_data.append({
                "危机ID": c.id,
                "类型": c.type,
                "严重程度": c.severity,
                "状态": "已解决" if c != active_crisis else "处理中",
                "时间": c.created_at.strftime("%H:%M:%S")
            })
        st.dataframe(pd.DataFrame(history_data), use_container_width=True, hide_index=True)


def main():
    """主函数"""
    init_session_state()

    # 侧边栏导航
    st.sidebar.markdown("## 🧭 功能导航")

    # 页面与显示内容的对应关系：
    # dashboard   -> show_dashboard()        场站地图、待排运单
    # smart_order -> show_smart_order_input() 自然语言下单、AI解析
    # scheduling  -> show_scheduling()       排程方案、评分分析
    # crisis      -> show_crisis_simulation() 危机场景、应对演练
    # anomaly     -> show_anomaly_monitor()  异常列表、处置建议
    # price       -> show_price_analysis()   运价区间、偏离检查
    # feedback    -> show_feedback_summary()  采纳率、覆写记录
    # architecture-> show_architecture()     五层架构说明
    pages = [
        ("dashboard", "📊 调度工作台", "场站地图、待排运单"),
        ("smart_order", "🤖 智能订单", "自然语言下单、AI解析"),
        ("scheduling", "🔄 组合排程", "排程方案、评分分析"),
        ("crisis", "🚨 危机模拟", "危机场景、应对演练"),
        ("anomaly", "⚠️ 异常监控", "异常列表、处置建议"),
        ("price", "💰 运价分析", "运价区间、偏离检查"),
        ("feedback", "📊 反馈统计", "采纳率、覆写记录"),
        ("architecture", "🏗️ 系统架构", "五层架构说明"),
    ]

    # 使用session_state跟踪当前页面
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "dashboard"

    # 渲染导航按钮
    for page_id, page_name, page_desc in pages:
        is_active = st.session_state.current_page == page_id

        # 使用按钮模拟导航卡片
        if st.sidebar.button(
            f"**{page_name}**\n{page_desc}",
            key=f"nav_{page_id}",
            use_container_width=True,
            type="primary" if is_active else "secondary"
        ):
            st.session_state.current_page = page_id
            st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.markdown("""
    ### 📌 项目说明
    - **产品**: 象屿智运车货匹配智能体
    - **版本**: V1.0 + V1.1
    - **数据来源**: Mock数据演示
    - **评分制度**: 0-5分制
    """)

    # 显示头部
    show_header()

    # 关键指标卡（待排运单/可用车辆等）仅属于调度工作台
    if st.session_state.current_page == "dashboard":
        show_metrics()

    # 根据当前页面显示内容（与侧边栏按钮一一对应）
    current_page = st.session_state.current_page

    if current_page == "dashboard":
        show_dashboard()

    elif current_page == "smart_order":
        show_smart_order_input()

    elif current_page == "scheduling":
        show_scheduling()
        if st.session_state.get('show_override_dialog'):
            show_override_dialog()

    elif current_page == "crisis":
        show_crisis_simulation()

    elif current_page == "anomaly":
        show_anomaly_monitor()

    elif current_page == "price":
        show_price_analysis()

    elif current_page == "feedback":
        show_feedback_summary()

    elif current_page == "architecture":
        show_architecture()


if __name__ == "__main__":
    main()
