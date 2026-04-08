# 景点分类表迁移（business 表与 system 同库，放在 system 下执行）
from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
    CREATE TABLE IF NOT EXISTS `business_scenic_category` (
        `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
        `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
        `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
        `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
        `name` VARCHAR(100) NOT NULL COMMENT '分类名称',
        `icon` VARCHAR(200) COMMENT '图标（类名或 URL）',
        `sort` INT NOT NULL COMMENT '排序' DEFAULT 0
    ) CHARACTER SET utf8mb4 COMMENT='景点分类配置表';
    """


async def downgrade(db: BaseDBAsyncClient) -> str:
    return "DROP TABLE IF EXISTS `business_scenic_category`;"
