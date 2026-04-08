# 景点分类表增加「是否显示」字段：0 隐藏 1 显示
from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
    ALTER TABLE `business_scenic_category`
    ADD COLUMN `is_show` SMALLINT NOT NULL DEFAULT 1 COMMENT '是否显示：0隐藏 1显示';
    """


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
    ALTER TABLE `business_scenic_category` DROP COLUMN `is_show`;
    """
