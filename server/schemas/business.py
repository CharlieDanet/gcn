# _*_ coding : UTF-8 _*_
# @Time : 2026/03/11
# @Comment : 业务模块数据传输对象 (DTO) 定义。
# 核心目标：利用 Pydantic V2 的强校验能力，在进入数据库前拦截非法数据，防范“刁民”恶意刷分。

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Any
from decimal import Decimal
import re


class ScenicSaveSchema(BaseModel):
    """
    景点保存/更新模型：仅供管理员后台使用。
    包含了景点详情、感性维度评分、交通及地理坐标等全量字段。
    """
    id: Optional[str] = None
    name: str = Field(..., min_length=2, max_length=100, description="景点名称，至少2个字")
    category: int = Field(..., description="1:户内, 2:户外, 3:混合, 4:自然, 5:野地, 6:乡村")
    summary: Optional[str] = Field(None, max_length=500, description="一句话简介")
    description: Optional[str] = Field(None, description="富文本详细描述内容")
    main_image: Optional[str] = Field(None, description="主封面图的 URL 路径")
    images: List[str] = Field(default_factory=list, description="景点图集，存储为 URL 字符串数组")

    # --- 算法核心：5 维度感性分值 ---
    # 防刁民点：通过 ge=0, le=1 强制约束分值范围。
    # 这里的数值直接参与 LightGCN 的矩阵运算，一旦出现异常值（如 999）会导致推荐模型坍塌。
    dim_score_1: float = Field(0.0, ge=0, le=1, description="特征维度1(如:治愈度)")
    dim_score_2: float = Field(0.0, ge=0, le=1, description="特征维度2(如:避世感)")
    dim_score_3: float = Field(0.0, ge=0, le=1, description="特征维度3(如:烟火气)")
    dim_score_4: float = Field(0.0, ge=0, le=1, description="特征维度4(如:古风感)")
    dim_score_5: float = Field(0.0, ge=0, le=1, description="特征维度5(如:自然美)")

    # --- 运营与环境细节 ---
    opening_hours: str = Field("09:00-18:00", description="营业时间段，格式必须为 HH:mm-HH:mm")
    ticket_price: Decimal = Field(Decimal("0.0"), ge=0, description="门票价格，采用高精度 Decimal 存储")
    address: Optional[str] = Field(None, description="详细地理地址")
    longitude: Optional[Decimal] = Field(None, description="经度坐标")
    latitude: Optional[Decimal] = Field(None, description="纬度坐标")
    status: int = Field(1, description="景点状态：0:下架, 1:营业, 2:维护, 3:封禁")

    @field_validator('opening_hours')
    @classmethod
    def validate_hours(cls, v):
        """
        防刁民点：正则锁定时间格式。
        防止管理员在后台乱填导致后端解析营业状态时崩溃。
        """
        if not re.match(r"^\d{2}:\d{2}-\d{2}:\d{2}$", v):
            raise ValueError('营业时间格式必须为 HH:mm-HH:mm，例如 08:30-17:00')
        return v


class CategorySaveSchema(BaseModel):
    """景点分类保存：id 为空为新增，否则为编辑"""
    id: Optional[str] = None
    name: str = Field(..., min_length=1, max_length=100, description="分类名称")
    icon: Optional[str] = Field(None, max_length=200, description="图标")
    sort: int = Field(0, description="排序")
    is_show: Optional[int] = Field(None, ge=0, le=1, description="是否显示：0 隐藏，1 显示；不传则保持原值/新增默认 1")


class InteractionPostSchema(BaseModel):
    """
    用户交互模型：处理点赞、收藏、评价、追评等动态行为。
    是协同过滤算法（LightGCN）获取用户偏好信号的主要入口。
    """
    scenic_id: str = Field(..., description="目标景点 ID")
    # ActionType 定义：0:点击, 1:收藏, 2:评价, 3:追评, 11:不感兴趣
    action_type: int = Field(..., description="交互行为类型码")

    # --- 针对评价(2)与追评(3)的深度内容 ---
    rating: Optional[int] = Field(None, ge=1, le=5, description="用户评分：1-5星")
    content: Optional[str] = Field(None, max_length=1000, description="文字评论内容")
    images: List[str] = Field(default_factory=list, description="评论配图数组")

    # 追评逻辑关键：parent_id 必须指向前一条主评论的记录 ID
    parent_id: Optional[str] = Field(None, description="父评论 ID（仅在追评类型下有效）")

    @field_validator('content')
    @classmethod
    def check_content(cls, v, info):
        """
        防刁民点：恶意评价拦截。
        1. 针对评价(2)和追评(3)，强制检查内容字数。
        2. 拒绝“好”、“666”等无意义水贴，保证推荐算法的数据质量。
        """
        action_type = info.data.get('action_type')
        if action_type in [2, 3]:
            if not v or len(v.strip()) < 5:
                raise ValueError('为了保证推荐质量，评价或追评内容不能少于 5 个字符。')
        return v