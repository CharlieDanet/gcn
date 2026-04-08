# _*_ coding : UTF-8 _*_
# @Comment : 系统监控网关 - 提供算法性能趋势数据

from fastapi import APIRouter
from models.metric import AlgorithmMetric

router = APIRouter(prefix="/v1/monitor", tags=["系统监控"])


@router.get("/metrics/trend")
async def get_algorithm_trend():
    """
    【算法进化趋势】
    获取最近 15 次炼丹的指标变化，用于前端绘制折线图。
    """
    # 查询最近的 15 条记录，按时间升序排列
    history = await AlgorithmMetric.all().order_by("created_at").limit(15)

    # 格式化为前端图表容易处理的格式
    dates = []
    recalls = []
    ndcgs = []

    for record in history:
        # 只保留时分秒，方便坐标轴展示
        dates.append(record.created_at.strftime("%m-%d %H:%M"))
        recalls.append(round(record.recall, 4))
        ndcgs.append(round(record.ndcg, 4))

    return {
        "code": 200,
        "msg": "success",
        "data": {
            "labels": dates,
            "datasets": [
                {"label": "Recall@10", "data": recalls},
                {"label": "NDCG@10", "data": ndcgs}
            ]
        }
    }