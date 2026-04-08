# _*_ coding : UTF-8 _*_
# @Comment : 交互信号采集网关 - 行为数据实时入库
# @Logic : 接收信号 -> 唯一约束检测 -> 自动去重 -> 存入“炼丹”原材料库

from fastapi import APIRouter, Request, Query
from pydantic import BaseModel, Field
from models.behavior import BehaviorTracker, SignalType
from tortoise.exceptions import IntegrityError

router = APIRouter(prefix="/v1/signal", tags=["信号采集"])

class SignalEnvelope(BaseModel):
    """
    信号信封：规范化前端传输的行为数据。
    防刁民点：强制要求 scenic_id 格式，拒绝异常打分。
    """
    scenic_id: str = Field(..., description="景点 UUID")
    type: SignalType = Field(..., description="行为枚举 (CLICK/COLLECT等)")
    score: float = Field(None, ge=0, le=5, description="用户打分 (0-5分)")

@router.post("/emit")
async def collect_scenic_signal(
    envelope: SignalEnvelope,
    request: Request,
    user_id: str = Query(..., description="用户标识")
):
    """
    【信号采集网关】
    功能：实时捕获用户兴趣点，为凌晨三点的自动化炼丹提供最新素材。
    """
    # 1. 获取客户端环境指纹（用于风控溯源）
    trace_ip = request.client.host
    user_agent = request.headers.get("user-agent", "unknown")

    try:
        # 2. 原子化存入数据库
        # 【防刁民设计】：利用数据库的 unique_together (user, scenic, signal_type, is_active)
        # 逻辑：如果同一个用户在 1 秒内点了 10 次收藏，数据库只产生 1 条有效记录。
        tracker, created = await BehaviorTracker.get_or_create(
            user_id=user_id,
            scenic_id=envelope.scenic_id,
            signal_type=envelope.type,
            is_active=True,
            defaults={
                "impact_score": envelope.score,
                "trace_ip": trace_ip,
                "device_fingerprint": user_agent
            }
        )

        if not created:
            # 如果信号已存在（如重复点赞），我们可以选择更新其时间戳或内容，但不增加样本权重。
            tracker.impact_score = envelope.score or tracker.impact_score
            await tracker.save()
            msg = "信号已同步更新"
        else:
            msg = "新信号已成功捕获"

        return {
            "code": 200,
            "msg": msg,
            "data": {"id": str(tracker.id), "is_new": created}
        }

    except IntegrityError:
        # 话术：数据库级别的防连刷拦截
        return {"code": 400, "msg": "操作异常频繁，已被系统拦截"}