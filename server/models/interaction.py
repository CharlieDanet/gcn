# _*_ coding : UTF-8 _*_
# @Comment : 用户行为交互模型 (The "Data Fuel" for LightGCN)
# @Logic : 记录用户在系统内的全生命周期行为，支撑 6:2:1:1 仿真决策链路。
# @Security : 集成物理级唯一索引与审核网关，确保 R 矩阵 (User-Item Matrix) 的纯净性。

from enum import IntEnum
from tortoise import fields
from .common import BaseModel

class ActionType(IntEnum):
    """
    交互行为类型枚举
    【算法逻辑】：不同的行为代表了对景点不同的“兴趣深度”。
    通过赋予不同的权重 $w$，我们可以让 LightGCN 更精准地捕捉到用户的真爱。
    """
    CLICK = 0      # 点击/浏览：基础正向信号 (权重 $w=1.0$)
    FAVORITE = 1   # 收藏：强正向信号，极高出行意图 (权重 $w=4.5$)
    RATING = 2     # 评分/评价：显式反馈，用户直接打分 (权重 $w=1.0 \sim 5.0$)
    FOLLOW_UP = 3  # 追评：长周期反馈，代表对景点有持续记忆 (权重 $w=2.0$)
    SHARE = 4      # 分享：强传播信号，代表极度认可 (权重 $w=5.0$)
    LIKE = 5       # 🌟 点赞：中等正向信号 (权重 $w=3.0$)

    # --- 负反馈及反悔机制 ---
    UNFAVORITE = 10 # 取消收藏 (业务逻辑处理)
    DISLIKE = 11    # 不感兴趣：算法避雷针，强烈的负向信号 (权重 $w=-2.0$)
    UNLIKE = 12     # 取消点赞

class AuditStatus(IntEnum):
    """
    审核状态枚举：评价内容的质量网关
    【防刁民点】：防止“刁民”通过刷恶意评价、广告来污染算法训练集。
    """
    PENDING = 0   # 待审核：新产生的评价默认状态，不进入推荐模型
    APPROVED = 1  # 审核通过：高质量数据，作为“炼丹炉”的原材料
    REJECTED = 2  # 审核拒绝：物理隔离，不展示，不训练
    SPAM = 3      # 垃圾/刷分：被风控系统自动拦截的恶意数据

class UserInteraction(BaseModel):
    """
    用户交互记录：LightGCN 构建 $R$ 矩阵 (User-Item Interaction Matrix) 的唯一数据源。
    """
    # --- 1. 核心关联关系 (Nodes in the Graph) ---
    # 关联 system 模块的用户和 business 模块的景点
    user = fields.ForeignKeyField(
        "system.SystemUser",
        related_name="interactions",
        description="操作用户(UUID)"
    )
    scenic = fields.ForeignKeyField(
        "business.ScenicSpot",
        related_name="interactions",
        description="操作景点(UUID)"
    )

    # --- 2. 行为属性 ---
    action_type = fields.IntEnumField(ActionType, description="具体行为类型")

    # --- 3. 评价反馈（针对 RATING 类型） ---
    rating = fields.SmallIntField(null=True, description="星级评分(1-5)")
    content = fields.TextField(null=True, description="评价内容")
    content_count = fields.IntField(default=0, description="字数统计（用于判定评价含金量）")
    images = fields.JSONField(null=True, description="晒图URL数组")

    # --- 4. 社交递归逻辑 ---
    # 【优化点】：采用自关联外键。支持“评价-追评-回复”这种树状社交链路。
    parent = fields.ForeignKeyField(
        "business.UserInteraction",
        related_name="replies",
        null=True,
        on_delete=fields.CASCADE,
        description="父级记录ID（用于追评）"
    )

    # --- 5. 环境指纹与安全防御 ---
    audit_status = fields.IntEnumField(
        AuditStatus,
        default=AuditStatus.APPROVED,
        description="审核状态"
    )
    ip_address = fields.CharField(max_length=45, null=True, description="IP溯源")
    user_agent = fields.CharField(max_length=500, null=True, description="设备特征指纹")

    # 【核心开关】：is_valid=False 时，导出脚本会自动忽略该条记录。
    # 场景：当用户取消收藏时，我们将原记录标记为无效，保留其历史价值用于流失率分析。
    is_valid = fields.BooleanField(default=True, description="记录当前是否有效")

    # --- 🌟 炼丹辅助：权重自动计算器 ---
    @property
    def algo_weight(self) -> float:
        """
        根据动作类型自动匹配推荐权重。
        话术：通过将业务权重解耦在模型层，保证了‘导出’与‘推理’环节的数学一致性。
        """
        weights = {
            ActionType.CLICK: 1.0,
            ActionType.LIKE: 3.0,
            ActionType.FAVORITE: 4.5,
            ActionType.SHARE: 5.0,
            ActionType.DISLIKE: -2.0,
            ActionType.FOLLOW_UP: 2.0
        }
        # 如果是评分，权重直接采用其打分分值
        if self.action_type == ActionType.RATING and self.rating:
            return float(self.rating)
        return weights.get(self.action_type, 1.0)

    class Meta:
        table = "business_interaction"
        app = "business"

        # 【防刁民核心：物理级约束】
        # 这里锁死了：同一个用户对同一个景点、同一种行为、在同一个评价链下、处于同种效力状态时，
        # 数据库仅允许存在一条记录。
        # 刁民想通过连点“点赞”来刷分？数据库底层会直接拦截，保护了 $R$ 矩阵中数据的唯一性。
        unique_together = (("user", "scenic", "action_type", "parent", "is_valid"),)

        # 【性能优化：复合索引】
        # 1. 算法拉取索引：大幅提升 export_to_recbole 脚本提取 User-Item 对的速度。
        # 2. 时序索引：满足 6:2:1:1 仿真中对“最新交互”进行热度分析的需求。
        indexes = [
            ("user_id", "scenic_id", "action_type", "is_valid"),
            ("created_at", "action_type")  # 用于热度榜统计优化
        ]