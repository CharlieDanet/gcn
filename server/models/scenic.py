# _*_ coding : UTF-8 _*_
# @Comment : 乡村景点主体模型文件，负责存储景点的静态详情、地理环境及推荐维度得分。
# 及 LightGCN 算法所需的维度特征。

from enum import IntEnum
from tortoise import fields
from .common import BaseModel

# 景点所属的物理环境分类，用于前端筛选和算法冷启动过滤
class ScenicCategory(IntEnum):
    INDOOR = 1          # 纯户内（如文化展馆、书店）
    OUTDOOR = 2         # 纯户外（如森林、大草甸）
    HYBRID = 3          # 户内外结合（如带有院落的民宿景点）
    NATURAL = 4         # 自然风景（未经人工过度开发的区域）
    WILD_TOUR = 5       # 野地旅游/探险（高难度、低开发度）
    RURAL_LIFE = 6      # 乡村生活（农家乐、采摘园、古村落）

# 景点的运营管理状态，控制该景点在前端的可见性和访问性
class ScenicStatus(IntEnum):
    CLOSED = 0         # 永久下架：该景点不再对外开放，搜索不可见
    OPEN = 1           # 正常营业：所有用户均可查看并产生交互
    MAINTENANCE = 2    # 临时维护：前端显示维护中，不可产生收藏等操作
    BANNED = 3         # 违规封禁：由系统管理员手动操作屏蔽

# 乡村景点核心模型类，记录景点的所有业务细节
class ScenicSpot(BaseModel):
    # --- 1. 基础展示信息：用于前端列表和详情页展示 ---
    name = fields.CharField(max_length=200, description="景点名称")
    category = fields.IntEnumField(ScenicCategory, default=ScenicCategory.NATURAL, description="景点分类")
    # 主关联：管理端配置的分类；DB 列为 category_config_id（Tortoise 外键自动生成）
    category_config = fields.ForeignKeyField(
        "business.ScenicCategoryItem",
        null=True,
        related_name="scenics",
        description="关联分类配置表（管理端配置的分类 ID）"
    )
    summary = fields.CharField(max_length=500, null=True, description="一句话简介")
    description = fields.TextField(null=True, description="深度背景描述")
    main_image = fields.CharField(max_length=500, null=True, description="主封面图 URL")
    images = fields.JSONField(null=True, description="景点图集 URL 数组")

    # --- 2. 算法推荐维度：核心权重位，用于 LightGCN 的特征向量计算 ---
    # 这五个位置固定，但业务含义可变。例如 dim_1 今年代表“治愈”，明年可代表“体力消耗”。
    # 这里的含义是动态的，可根据年度趋势（如“特种兵”、“治愈系”）随时在业务层重新定义。
    # LightGCN 算法直接读取这 5 个浮点数作为 Item Embedding 的初始参考。
    dim_score_1 = fields.FloatField(default=0.0, description="维度1得分（例如：治愈度/体力消耗）")
    dim_score_2 = fields.FloatField(default=0.0, description="维度2得分（例如：避世感/照骗率）")
    dim_score_3 = fields.FloatField(default=0.0, description="维度3得分（例如：烟火气/社交性）")
    dim_score_4 = fields.FloatField(default=0.0, description="维度4得分（例如：古风感/科幻感）")
    dim_score_5 = fields.FloatField(default=0.0, description="维度5得分（例如：自然美/工业风）")

    # --- 3. 环境与气候细节：解决用户“该穿什么、空气好不好”的痛点 ---
    avg_temperature = fields.CharField(max_length=50, null=True, description="季节平均气温")
    air_quality_index = fields.CharField(max_length=50, null=True, description="空气质量等级")
    best_season = fields.CharField(max_length=100, null=True, description="建议游玩季节")
    weather_tips = fields.TextField(null=True, description="穿着建议/气候预警")

    # --- 4. 交通与便利度信息：采用 JSON 存储，支持未来灵活扩展新的交通方式 ---
    # 示例格式：{"bus": true, "parking": "车位充裕", "distance": 15.5}
    transportation = fields.JSONField(null=True, description="详细交通支持（公交、地铁、自驾等）")
    parking_info = fields.CharField(max_length=200, null=True, description="停车位具体详情")
    distance_from_city = fields.FloatField(default=0.0, description="距离最近城市中心点的公里数")

    # --- 5. 运营数据与地理坐标：用于地图定位和门票核算 ---
    status = fields.IntEnumField(ScenicStatus, default=ScenicStatus.OPEN, description="运营状态")
    ticket_price = fields.DecimalField(max_digits=10, decimal_places=2, default=0.0, description="门票价格")
    address = fields.CharField(max_length=500, null=True, description="地理位置详细地址")
    longitude = fields.DecimalField(max_digits=12, decimal_places=8, null=True, description="经度坐标")
    latitude = fields.DecimalField(max_digits=12, decimal_places=8, null=True, description="纬度坐标")
    opening_hours = fields.CharField(max_length=100, default="09:00-18:00", description="开放时间段")

    class Meta:
        table = "business_scenic_spot"
        app = "business"
        ordering = ["-created_at"]