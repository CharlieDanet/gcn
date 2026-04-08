from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        CREATE TABLE IF NOT EXISTS `casbin_rule` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `ptype` VARCHAR(255) NOT NULL COMMENT '策略类型 (p=policy, g=grouping)',
    `v0` VARCHAR(255) COMMENT '第一个参数 (通常是 sub/角色)',
    `v1` VARCHAR(255) COMMENT '第二个参数 (通常是 obj/资源路径)',
    `v2` VARCHAR(255) COMMENT '第三个参数 (通常是 act/HTTP方法)',
    `v3` VARCHAR(255) COMMENT '第四个参数 (扩展字段)',
    `v4` VARCHAR(255) COMMENT '第五个参数 (扩展字段)',
    `v5` VARCHAR(255) COMMENT '第六个参数 (扩展字段)'
) CHARACTER SET utf8mb4 COMMENT='Casbin权限策略表';
CREATE TABLE IF NOT EXISTS `system_config` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `name` VARCHAR(100) NOT NULL COMMENT '配置名称',
    `key` VARCHAR(100) NOT NULL COMMENT '配置键名',
    `value` LONGTEXT NOT NULL COMMENT '配置值',
    `group_name` VARCHAR(50) COMMENT '配置分组' DEFAULT 'system',
    `type` BOOL NOT NULL COMMENT '系统内置' DEFAULT 0,
    `remark` LONGTEXT COMMENT '备注'
) CHARACTER SET utf8mb4 COMMENT='系统配置表';
CREATE TABLE IF NOT EXISTS `system_department` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `name` VARCHAR(50) NOT NULL COMMENT '部门名称',
    `parent_id` VARCHAR(50) COMMENT '上级部门ID',
    `sort` INT NOT NULL COMMENT '排序权重（0最高）' DEFAULT 0,
    `phone` VARCHAR(30) COMMENT '部门电话',
    `principal` VARCHAR(64) NOT NULL COMMENT '部门负责人',
    `email` VARCHAR(128) COMMENT '部门邮箱',
    `status` SMALLINT NOT NULL COMMENT '状态（0正常 1停用）' DEFAULT 1,
    `remark` VARCHAR(255) COMMENT '备注信息'
) CHARACTER SET utf8mb4 COMMENT='系统部门表';
CREATE TABLE IF NOT EXISTS `system_file` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `name` VARCHAR(255) NOT NULL COMMENT '原始文件名',
    `storage_key` VARCHAR(500) NOT NULL COMMENT '存储key',
    `url` VARCHAR(1000) NOT NULL COMMENT '访问URL',
    `size` BIGINT NOT NULL COMMENT '文件大小(字节)' DEFAULT 0,
    `file_type` VARCHAR(20) NOT NULL COMMENT '文件类型' DEFAULT 'other',
    `mime_type` VARCHAR(100) COMMENT 'MIME类型',
    `extension` VARCHAR(20) COMMENT '文件扩展名',
    `hash` VARCHAR(64) COMMENT '文件MD5',
    `storage_type` VARCHAR(20) NOT NULL COMMENT '存储类型' DEFAULT 'local',
    `folder` VARCHAR(255) NOT NULL COMMENT '所属文件夹' DEFAULT '',
    `uploader_id` VARCHAR(36) COMMENT '上传者ID',
    `uploader_name` VARCHAR(50) COMMENT '上传者名称',
    `remark` LONGTEXT COMMENT '备注'
) CHARACTER SET utf8mb4 COMMENT='系统文件表';
CREATE TABLE IF NOT EXISTS `system_permission` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `menu_type` SMALLINT NOT NULL COMMENT '权限类型（0菜单、1按钮、2接口）' DEFAULT 0,
    `parent_id` CHAR(36) COMMENT '父权限ID',
    `name` VARCHAR(255) COMMENT '权限名称/路由名称',
    `path` VARCHAR(255) COMMENT '路由路径/接口路径',
    `component` VARCHAR(255) COMMENT '前端组件路径',
    `title` VARCHAR(255) COMMENT '菜单标题/权限名称',
    `icon` VARCHAR(255) COMMENT '图标',
    `api_path` VARCHAR(255) COMMENT 'API接口路径（支持通配符，如 /api/user/*）',
    `api_method` JSON COMMENT 'HTTP请求方法列表（如 [\'GET\', \'POST\', \'PUT\', \'DELETE\']）',
    `data_scope` SMALLINT COMMENT '数据权限范围（1全部、2本部门及下属、3仅本部门、4仅本人）' DEFAULT 4,
    `showBadge` BOOL COMMENT '是否显示角标',
    `showTextBadge` VARCHAR(255) COMMENT '显示的角标文本',
    `isHide` BOOL COMMENT '是否隐藏',
    `isHideTab` BOOL COMMENT '是否隐藏标签',
    `link` VARCHAR(255) COMMENT '外部链接',
    `isIframe` BOOL COMMENT '是否内嵌iframe',
    `keepAlive` BOOL COMMENT '是否缓存',
    `isFirstLevel` BOOL COMMENT '是否一级菜单',
    `fixedTab` BOOL COMMENT '是否固定标签',
    `activePath` VARCHAR(255) COMMENT '激活路径',
    `isFullPage` BOOL COMMENT '是否全屏',
    `order` INT COMMENT '排序' DEFAULT 999,
    `authTitle` VARCHAR(255) COMMENT '权限标题（按钮显示名称）',
    `authMark` VARCHAR(255) COMMENT '权限标识（如 user:btn:add）',
    `min_user_type` SMALLINT NOT NULL COMMENT '最低用户身份要求（0超级管理员，1管理员，2部门管理员，3普通用户）' DEFAULT 3,
    `remark` VARCHAR(500) COMMENT '备注说明'
) CHARACTER SET utf8mb4 COMMENT='系统权限表';
CREATE TABLE IF NOT EXISTS `system_role` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `role_name` VARCHAR(255) NOT NULL COMMENT '角色名称',
    `role_code` VARCHAR(255) NOT NULL UNIQUE COMMENT '角色编码',
    `role_description` VARCHAR(255) COMMENT '角色描述',
    `status` SMALLINT NOT NULL COMMENT '角色状态' DEFAULT 1,
    `department_id` CHAR(36) COMMENT '所属部门',
    CONSTRAINT `fk_system_r_system_d_e48c2c6c` FOREIGN KEY (`department_id`) REFERENCES `system_department` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COMMENT='系统角色表';
CREATE TABLE IF NOT EXISTS `system_user` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `username` VARCHAR(255) NOT NULL COMMENT '用户名',
    `password` VARCHAR(255) NOT NULL COMMENT '密码',
    `email` VARCHAR(255) COMMENT '邮箱',
    `phone` VARCHAR(30) COMMENT '手机号',
    `nickname` VARCHAR(255) COMMENT '昵称',
    `avatar` VARCHAR(512) COMMENT '头像',
    `gender` SMALLINT NOT NULL COMMENT '性别（0未知，1男，2女）' DEFAULT 0,
    `status` SMALLINT NOT NULL COMMENT '用户状态（1启用，0禁用）' DEFAULT 1,
    `user_type` SMALLINT NOT NULL COMMENT '用户身份标识（0超级管理员，1管理员，2部门管理员，3普通用户）' DEFAULT 3,
    `department_id` CHAR(36) COMMENT '所属部门',
    CONSTRAINT `fk_system_u_system_d_be2511f2` FOREIGN KEY (`department_id`) REFERENCES `system_department` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COMMENT='用户表';
CREATE TABLE IF NOT EXISTS `system_login_log` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `login_ip` VARCHAR(256) NOT NULL COMMENT '登录IP地址',
    `login_location` VARCHAR(255) COMMENT '登录地点',
    `browser` VARCHAR(255) COMMENT '浏览器类型',
    `os` VARCHAR(255) COMMENT '操作系统',
    `status` SMALLINT NOT NULL COMMENT '登录状态（1成功，0失败）' DEFAULT 1,
    `session_id` VARCHAR(36) COMMENT '会话ID',
    `user_id` CHAR(36) NOT NULL COMMENT '用户ID',
    CONSTRAINT `fk_system_l_system_u_f06a9c1a` FOREIGN KEY (`user_id`) REFERENCES `system_user` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COMMENT='系统访问记录表';
CREATE TABLE IF NOT EXISTS `system_notification` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `title` VARCHAR(200) NOT NULL COMMENT '通知标题',
    `content` LONGTEXT NOT NULL COMMENT '通知内容',
    `type` SMALLINT NOT NULL COMMENT '通知类型：0登录通知 1全局公告 2系统消息' DEFAULT 2,
    `scope` SMALLINT NOT NULL COMMENT '通知范围：0全部 1指定部门 2指定用户' DEFAULT 0,
    `scope_ids` JSON COMMENT '范围ID列表（部门ID或用户ID）',
    `status` SMALLINT NOT NULL COMMENT '状态：0草稿 1已发布 2已撤回' DEFAULT 0,
    `priority` SMALLINT NOT NULL COMMENT '优先级：0普通 1重要 2紧急' DEFAULT 0,
    `publish_time` DATETIME(6) COMMENT '发布时间',
    `expire_time` DATETIME(6) COMMENT '过期时间',
    `creator_id` CHAR(36) COMMENT '创建者',
    CONSTRAINT `fk_system_n_system_u_39072ccb` FOREIGN KEY (`creator_id`) REFERENCES `system_user` (`id`) ON DELETE SET NULL
) CHARACTER SET utf8mb4 COMMENT='系统通知表';
CREATE TABLE IF NOT EXISTS `system_operation_log` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `operation_name` VARCHAR(255) NOT NULL COMMENT '操作名称',
    `operation_type` SMALLINT NOT NULL COMMENT '操作类型（增删改查）',
    `request_path` LONGTEXT NOT NULL COMMENT '请求路径',
    `request_method` VARCHAR(10) NOT NULL COMMENT '请求方法',
    `host` VARCHAR(50) NOT NULL COMMENT '主机地址',
    `location` VARCHAR(255) COMMENT '操作地点',
    `user_agent` LONGTEXT COMMENT '用户请求头',
    `browser` VARCHAR(255) COMMENT '浏览器类型',
    `os` VARCHAR(255) COMMENT '操作系统',
    `request_params` LONGTEXT COMMENT '请求参数',
    `response_result` LONGTEXT COMMENT '返回结果',
    `status` SMALLINT NOT NULL COMMENT '操作状态（1成功，0失败）' DEFAULT 1,
    `cost_time` DOUBLE NOT NULL COMMENT '消耗时间（毫秒）' DEFAULT 0,
    `operator_id` CHAR(36) COMMENT '操作人员',
    CONSTRAINT `fk_system_o_system_u_cd4ec4b5` FOREIGN KEY (`operator_id`) REFERENCES `system_user` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COMMENT='操作日志表';
CREATE TABLE IF NOT EXISTS `system_user_role` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `role_id` CHAR(36),
    `user_id` CHAR(36) COMMENT '用户ID',
    CONSTRAINT `fk_system_u_system_r_a99c1e1f` FOREIGN KEY (`role_id`) REFERENCES `system_role` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_system_u_system_u_0ff68ddb` FOREIGN KEY (`user_id`) REFERENCES `system_user` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COMMENT='用户角色中间表';
CREATE TABLE IF NOT EXISTS `user_notification` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `is_read` BOOL NOT NULL COMMENT '是否已读' DEFAULT 0,
    `read_time` DATETIME(6) COMMENT '阅读时间',
    `notification_id` CHAR(36) NOT NULL COMMENT '通知',
    `user_id` CHAR(36) NOT NULL COMMENT '用户',
    UNIQUE KEY `uid_user_notifi_notific_e98ae3` (`notification_id`, `user_id`),
    CONSTRAINT `fk_user_not_system_n_bef24610` FOREIGN KEY (`notification_id`) REFERENCES `system_notification` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_user_not_system_u_8a0cdbdd` FOREIGN KEY (`user_id`) REFERENCES `system_user` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COMMENT='用户通知关联表';
CREATE TABLE IF NOT EXISTS `aerich` (
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `version` VARCHAR(255) NOT NULL,
    `app` VARCHAR(100) NOT NULL,
    `content` JSON NOT NULL
) CHARACTER SET utf8mb4;
CREATE TABLE IF NOT EXISTS `business_scenic_spot` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `name` VARCHAR(200) NOT NULL COMMENT '景点名称',
    `category` SMALLINT NOT NULL COMMENT '景点分类' DEFAULT 4,
    `summary` VARCHAR(500) COMMENT '一句话简介',
    `description` LONGTEXT COMMENT '深度背景描述',
    `main_image` VARCHAR(500) COMMENT '主封面图 URL',
    `images` JSON COMMENT '景点图集 URL 数组',
    `dim_score_1` DOUBLE NOT NULL COMMENT '维度1得分（例如：治愈度/体力消耗）' DEFAULT 0,
    `dim_score_2` DOUBLE NOT NULL COMMENT '维度2得分（例如：避世感/照骗率）' DEFAULT 0,
    `dim_score_3` DOUBLE NOT NULL COMMENT '维度3得分（例如：烟火气/社交性）' DEFAULT 0,
    `dim_score_4` DOUBLE NOT NULL COMMENT '维度4得分（例如：古风感/科幻感）' DEFAULT 0,
    `dim_score_5` DOUBLE NOT NULL COMMENT '维度5得分（例如：自然美/工业风）' DEFAULT 0,
    `avg_temperature` VARCHAR(50) COMMENT '季节平均气温',
    `air_quality_index` VARCHAR(50) COMMENT '空气质量等级',
    `best_season` VARCHAR(100) COMMENT '建议游玩季节',
    `weather_tips` LONGTEXT COMMENT '穿着建议/气候预警',
    `transportation` JSON COMMENT '详细交通支持（公交、地铁、自驾等）',
    `parking_info` VARCHAR(200) COMMENT '停车位具体详情',
    `distance_from_city` DOUBLE NOT NULL COMMENT '距离最近城市中心点的公里数' DEFAULT 0,
    `status` SMALLINT NOT NULL COMMENT '运营状态' DEFAULT 1,
    `ticket_price` DECIMAL(10,2) NOT NULL COMMENT '门票价格' DEFAULT 0,
    `address` VARCHAR(500) COMMENT '地理位置详细地址',
    `longitude` DECIMAL(12,8) COMMENT '经度坐标',
    `latitude` DECIMAL(12,8) COMMENT '纬度坐标',
    `opening_hours` VARCHAR(100) NOT NULL COMMENT '开放时间段' DEFAULT '09:00-18:00'
) CHARACTER SET utf8mb4;
CREATE TABLE IF NOT EXISTS `business_interaction` (
    `id` CHAR(36) NOT NULL PRIMARY KEY COMMENT '主键',
    `is_del` BOOL NOT NULL COMMENT '删除标志' DEFAULT 0,
    `created_at` DATETIME(6) COMMENT '创建时间' DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) COMMENT '更新时间' DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `action_type` SMALLINT NOT NULL COMMENT '具体行为类型',
    `rating` SMALLINT COMMENT '评分(1-5星)',
    `content` LONGTEXT COMMENT '文字评价或追评的文字内容',
    `content_count` INT NOT NULL COMMENT '评价字数：用于过滤‘好评’、‘111’等无意义回复' DEFAULT 0,
    `images` JSON COMMENT '评价配图数组',
    `parent_id` VARCHAR(36) COMMENT '关联的初评记录 ID',
    `audit_status` SMALLINT NOT NULL COMMENT '审核状态' DEFAULT 1,
    `ip_address` VARCHAR(45) COMMENT '操作IP',
    `user_agent` VARCHAR(500) COMMENT '客户端指纹',
    `is_valid` BOOL NOT NULL COMMENT '该条交互记录当前是否有效' DEFAULT 1,
    `scenic_id` CHAR(36) NOT NULL COMMENT '操作对象景点',
    `user_id` CHAR(36) NOT NULL COMMENT '操作用户',
    UNIQUE KEY `uid_business_in_user_id_6daf63` (`user_id`, `scenic_id`, `action_type`, `parent_id`, `is_valid`),
    CONSTRAINT `fk_business_business_fea282ed` FOREIGN KEY (`scenic_id`) REFERENCES `business_scenic_spot` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_business_system_u_0a80825f` FOREIGN KEY (`user_id`) REFERENCES `system_user` (`id`) ON DELETE CASCADE,
    KEY `idx_business_in_parent__d16477` (`parent_id`),
    KEY `idx_business_in_user_id_116194` (`user_id`, `scenic_id`, `action_type`)
) CHARACTER SET utf8mb4 COMMENT='用户交互记录：支持追评递归与防恶意刷分';"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        """


MODELS_STATE = (
    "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"
    "QHFvh9mVDKBDbi9//T8WAUsT"
)
