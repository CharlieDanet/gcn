# _*_ coding : UTF-8 _*_
# @Comment : 行为追踪模型 - 记录用户在乡村旅游系统中的每一个“脚印”
# @Defense : 物理级唯一索引，防止“刁民”刷分，确保 LightGCN 矩阵 R 的稀疏度真实。

from enum import IntEnum
from tortoise import fields
from .common import BaseModel


class SignalType(IntEnum):
    """信号类型：定义用户对景点的兴趣强弱"""
    PEEK = 0  # 权重 1.0: 瞄一眼（点击）
    COLLECT = 1  # 权重 4.5: 想去（收藏）
    CRITIQUE = 2  # 权重 1-5: 评价（带分值）
    SPREAD = 4  # 权重 5.0: 安利（分享）
    VOTE = 5  # 权重 3.0: 认同（点赞）
    VETO = 11  # 权重 -2.0: 嫌弃（踩/不感兴趣）


class BehaviorTracker(BaseModel):
    """
    【行为追踪器】
    它是整个推荐系统的“燃料库”，记录用户 ID 与景点 ID 的关联。
    """
    user = fields.ForeignKeyField("system.SystemUser", related_name="signals")
    scenic = fields.ForeignKeyField("business.ScenicSpot", related_name="signals")

    # 信号特征
    signal_type = fields.IntEnumField(SignalType, description="行为信号类型")
    impact_score = fields.FloatField(null=True, description="显式评分(1-5)")
    feedback_text = fields.TextField(null=True, description="反馈内容")

    # 安全指纹 (抓刁民用)
    trace_ip = fields.CharField(max_length=45, null=True)
    device_fingerprint = fields.CharField(max_length=500, null=True)
    is_active = fields.BooleanField(default=True, index=True, description="软删除开关")

    class Meta:
        table = "business_behavior_tracker"
        app = "business"
        # 【物理防刷】：同人、同地、同信号、同效力，数据库只准存一份！
        unique_together = (("user", "scenic", "signal_type", "is_active"),)