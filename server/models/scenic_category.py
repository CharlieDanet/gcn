# _*_ coding: UTF-8 _*_
# @Comment: 景点分类配置表，用于管理分类名称、图标、排序等（与 ScenicSpot.category 枚举可并行使用）

from tortoise import fields
from .common import BaseModel


class ScenicCategoryItem(BaseModel):
    """景点分类项：ID、名称、图标、排序、创建时间"""

    name = fields.CharField(max_length=100, description="分类名称")
    icon = fields.CharField(max_length=200, null=True, description="图标（类名或 URL）")
    sort = fields.IntField(default=0, description="排序（数值越小越靠前）")
    is_show = fields.IntField(default=1, description="是否显示：0 隐藏，1 显示")

    class Meta:
        table = "business_scenic_category"
        app = "business"
        ordering = ["sort", "created_at"]
