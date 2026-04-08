# _*_ coding : UTF-8 _*_
# @Comment : 综合推荐网关 (v1.3) - 工业级单例架构版
# @Logic :
#   1. 算法召回(Recall): 利用 LightGCN 模型从海量景点中选出 top-20 潜质对象。
#   2. 业务重排(Re-ranking): 结合当前季节关键字对召回结果进行二次权重分配。
#   3. 理由映射(Reasoning): 为每个推荐结果匹配可解释性的推荐理由，对齐 6:2:1:1 仿真逻辑。
#   4. 安全过滤(Filtering): 强制过滤掉非“OPEN”状态的景点，确保数据安全性。

import os
import random
import logging
from typing import Dict, Optional
from fastapi import APIRouter, Query
from tortoise.functions import Count

# 导入数据库模型与枚举
from models.scenic import ScenicSpot, ScenicStatus
from models.interaction import ActionType, AuditStatus
# 导入我们加固过的推理引擎与工具
from utils.inference import ScenicRecommender
from utils.weather_engine import WeatherEngine
from scripts.run_lightgcn import get_latest_checkpoint

# 日志记录器：用于生产环境监控推荐引擎的健康度
logger = logging.getLogger("recommend_api")

router = APIRouter(prefix="", tags=["推荐系统"])

# --- [ 1. 推荐理由话术库 ] ---
# 话术设计原则：提升系统透明度，让游客感知到“为何推荐”。
REASON_TEMPLATES = {
    "seasonal": ["适配{season}：符合您当下的时令出行偏好", "{season}极荐：为您筛选出的时令打卡地"],
    "personalized": ["基于您的“{tag}”历史偏好推荐", "发现潜在兴趣：为您匹配的“{tag}”风格景点"],
    "social": ["圈内热议：近期社区交互热度极高", "口碑之选：被多位深度游客收藏"],
    "niche": ["宝藏发现：尚未被大众发掘的世外桃源", "独处静谧：避开人群的避世优选"]
}

# --- [ 2. 季节重排特征词 ] ---
SEASON_KEYWORDS = {
    "春季": ["花", "采摘", "踏青", "林", "芽"],
    "夏季": ["水", "溪", "避暑", "漂流", "林", "凉"],
    "秋季": ["秋", "晒秋", "红叶", "摄影", "古村"],
    "冬季": ["雪", "温泉", "火", "暖", "民宿", "冬"]
}

# --- [ 3. 单例引擎管理逻辑 ] ---
# 话术：LightGCN 模型通常占用 300MB~1GB 内存，使用字典做单例容器，
# 只有在模型文件更新时才重新加载，极大地节省了系统开销。
_RECOMMENDER_INSTANCES: Dict[str, ScenicRecommender] = {}


def get_engine_instance() -> Optional[ScenicRecommender]:
    """
    【单例工厂】获取或初始化最新的推荐引擎。
    """
    try:
        # 动态定位 server/saved 目录，兼容多种启动环境
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        model_dir = os.path.join(base_path, "saved")
        print(f"DEBUG: 正在搜索模型目录: {model_dir}")

        # 获取最新练成的“丹药”路径
        latest_model = get_latest_checkpoint(model_dir)
        print(f"DEBUG: 找到的最新模型路径: {latest_model}")

        if not latest_model:
            logger.warning("📭 未发现可用的 .pth 模型，AI 推荐功能将降级。")
            return None

        # 如果模型发生了变化（比如你重跑了流水线），则更新单例
        if latest_model not in _RECOMMENDER_INSTANCES:
            # 清空旧模型，防止显存/内存溢出
            _RECOMMENDER_INSTANCES.clear()
            _RECOMMENDER_INSTANCES[latest_model] = ScenicRecommender(latest_model)
            logger.info(f"🚀 推荐引擎已切换至最新模型: {os.path.basename(latest_model)}")

        return _RECOMMENDER_INSTANCES[latest_model]
    except Exception as e:
        logger.error(f"🚨 引擎加载失败: {e}")
        return None


# --- [ 4. 路由接口实现 ] ---


@router.get("/recommend/generate-summary", summary="免鉴权 AI 摘要生成 (开源 Mock 方案)")
async def generate_summary(scenic_name: str = Query(..., description="景点名称")):
    """
    根据景点名称返回一句优美的乡村推介语，免鉴权，用于表单“一句话简介”快速填充。
    采用开源 Prompt 模板库的 Mock 逻辑，便于演示与扩展。
    返回结构：{ "code": 200, "data": { "summary": "..." }, "msg": "success" }。
    """
    name = (scenic_name or "").strip()
    if not name:
        return {"code": 400, "data": None, "msg": "景点名称不能为空"}
    # 开源 Prompt 模板库：按关键字或长度选择话术
    if "苗寨" in name:
        summary = f"{name}：千户灯火，苗韵悠长，体验云端之上的原生态风情。"
    elif "古镇" in name or "古村" in name:
        summary = f"{name}：青砖黛瓦，岁月留痕，在慢时光里遇见诗与远方。"
    elif "梯田" in name:
        summary = f"{name}：层层叠叠，四季皆景，大地上的立体诗行。"
    elif len(name) > 5:
        summary = f"探秘{name}：山水之间有清风，在绝美自然中找回心灵的宁静。"
    else:
        summary = f"{name}欢迎您：一草一木皆风景，一砖一瓦皆故事，开启您的乡村诗意之旅。"
    return {"code": 200, "data": {"summary": summary}, "msg": "success"}


@router.get("/recommend/home")
async def get_home_recommendations(user_id: str = Query(None, description="用户 UUID")):
    """
    【首页综合推荐网关】
    包含：猜你喜欢(AI权重)、热门榜、收藏榜、宝藏发现。
    全函数包裹 try/except，崩溃时打日志并返回 500，避免莫名 404。
    """
    try:
        # A. 环境感知：根据天气引擎判定当前季节
        env_info = WeatherEngine.get_current_env()
        current_season = env_info.get("season", "夏季")
        keywords = SEASON_KEYWORDS.get(current_season, [])

        # B. 基础防御：所有推荐结果必须经过 ScenicStatus.OPEN 过滤
        base_query = ScenicSpot.filter(status=ScenicStatus.OPEN)

        # --- C. 【AI 猜你喜欢】可选：有引擎且带 user_id 时召回+重排；否则冷启动兜底 ---
        ai_final_results = []
        COLD_START_REASON = "为您精选：初次见面，推荐您去这些热门打卡地"
        COLD_START_BASE_SCORE = 0.5

        engine = get_engine_instance()
        if engine and user_id:
            # UserID 映射检查：不在模型中的用户直接走冷启动，跳过 get_top_k
            if hasattr(engine, "has_user") and not engine.has_user(user_id):
                logger.info("用户不在模型映射中，触发冷启动兜底策略")
                recall_uuids = []
            else:
                recall_uuids = None
                try:
                    recall_uuids = engine.get_top_k(user_id, k=20)
                except Exception:
                    logger.exception("AI Engine Error")
                    recall_uuids = None
            print(f"DEBUG: 用户 {user_id} 的召回结果条数: {len(recall_uuids) if recall_uuids else 0}")

            if recall_uuids and len(recall_uuids) > 0:
                candidates = await base_query.filter(id__in=recall_uuids).all()
                scored_results = []
                for spot in candidates:
                    try:
                        rank_pos = recall_uuids.index(str(spot.id))
                    except ValueError:
                        continue
                    base_score = 1.0 / (rank_pos + 1)
                    is_seasonal = any(word in (spot.summary or "") for word in keywords)
                    if is_seasonal:
                        final_score = base_score + 1.5
                        reason = random.choice(REASON_TEMPLATES["seasonal"]).format(season=current_season)
                    else:
                        final_score = base_score
                        reason = random.choice(REASON_TEMPLATES["personalized"]).format(tag=spot.category or "自然")
                    scored_results.append({"data": spot, "reason": reason, "score": final_score})
                scored_results.sort(key=lambda x: x["score"], reverse=True)
                ai_final_results = scored_results[:10]
            else:
                # 召回为空：冷启动兜底，从库中随机抽 10 个 OPEN 景点
                logger.info("用户无历史记录，触发冷启动兜底策略")
                pool = await base_query.limit(100).all()
                cold_start_spots = random.sample(pool, min(10, len(pool))) if pool else []
                ai_final_results = [
                    {"data": s, "reason": COLD_START_REASON, "score": COLD_START_BASE_SCORE}
                    for s in cold_start_spots
                ]
        elif user_id:
            # 无引擎但有 user_id：同样做冷启动兜底，避免“猜你喜欢”完全为空
            logger.info("无可用推荐引擎，触发冷启动兜底策略")
            pool = await base_query.limit(100).all()
            cold_start_spots = random.sample(pool, min(10, len(pool))) if pool else []
            ai_final_results = [
                {"data": s, "reason": COLD_START_REASON, "score": COLD_START_BASE_SCORE}
                for s in cold_start_spots
            ]

        # --- D. 榜单：热门、收藏、冷门 ---
        hot_data = await base_query.annotate(total=Count("interactions")) \
            .filter(interactions__is_valid=True, interactions__audit_status=AuditStatus.APPROVED) \
            .order_by("-total").limit(10)
        hot_list = [{"data": s, "reason": "当下火爆：全站近期访问热度 Top 1"} for s in hot_data]

        fav_data = await base_query.filter(interactions__action_type=ActionType.FAVORITE, interactions__is_valid=True) \
            .annotate(total=Count("interactions")).order_by("-total").limit(10)
        fav_list = [{"data": s, "reason": random.choice(REASON_TEMPLATES["social"])} for s in fav_data]

        niche_data = await base_query.annotate(total=Count("interactions")).order_by("total").limit(10)
        niche_list = [{"data": s, "reason": random.choice(REASON_TEMPLATES["niche"])} for s in niche_data]

        return {
            "code": 200,
            "msg": "success",
            "data": {
                "environment": env_info,
                "ai_personal": ai_final_results,
                "popular_rank": hot_list,
                "most_favorited": fav_list,
                "hidden_gems": niche_list
            }
        }
    except Exception as e:
        logger.error(f"Logic Error: {e}", exc_info=True)
        return {"code": 500, "msg": "推荐服务暂时下线", "data": None}