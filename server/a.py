import matplotlib.pyplot as plt
import matplotlib.patches as patches


# 定义绘制三线表形式的函数
def draw_table(ax, x, y, width, height, title, columns, color='#AED6F1'):
    # 表头部分
    rect = patches.Rectangle((x, y), width, 0.4, linewidth=1, edgecolor='#2C3E50', facecolor=color)
    ax.add_patch(rect)
    ax.text(x + width / 2, y + 0.2, title, ha='center', va='center', fontweight='bold', fontsize=9, color='white')

    # 表体部分
    rect_body = patches.Rectangle((x, y - height), width, height, linewidth=1, edgecolor='#2C3E50', facecolor='white',
                                  alpha=0.9)
    ax.add_patch(rect_body)

    # 填充字段 (使用特定标记区分 PK/FK)
    for i, col in enumerate(columns):
        if '(PK)' in col:
            f_color = '#C0392B'  # PK 红色
        elif '(FK)' in col:
            f_color = '#27AE60'  # FK 绿色
        else:
            f_color = '#2C3E50'  # 普通字段
        ax.text(x + 0.1, y - 0.2 - i * 0.25, col, ha='left', va='center', fontsize=8, color=f_color)


fig, ax = plt.subplots(figsize=(16, 12))
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis('off')

# 核心集群 8 张表 + 辅助表 5 张
tables = {
    # 人员画像集群 (蓝色)
    'User': (0.5, 8.5, 1.8, 1.3, 'sys_ordinary_user',
             ['id (PK)', 'username', 'real_name', 'gender', 'dorm_id (FK)', 'user_cat'], '#3498DB'),
    'Pref': (0.5, 5.5, 1.8, 1.1, 'biz_user_preference', ['user_id (PK/FK)', 'bed_time', 'game_habit', 'social_battery'],
             '#3498DB'),
    'Class': (0.5, 2.8, 1.8, 0.8, 'biz_class', ['id (PK)', 'class_name', 'major'], '#3498DB'),

    # 资源拓扑集群 (灰色)
    'Campus': (3.5, 9.2, 1.8, 0.6, 'sys_campus', ['id (PK)', 'campus_name'], '#7F8C8D'),
    'Building': (3.5, 7.3, 1.8, 1.1, 'dorm_building', ['id (PK)', 'campus_id (FK)', 'building_name', 'status'],
                 '#7F8C8D'),
    'Floor': (3.5, 5.0, 1.8, 0.6, 'dorm_floor', ['id (PK)', 'building_id (FK)', 'floor_no'], '#7F8C8D'),
    'Room': (3.5, 3.2, 1.8, 1.3, 'dorm_room', ['id (PK)', 'floor_id (FK)', 'room_no', 'capacity', 'status'], '#7F8C8D'),
    'Bed': (3.5, 0.8, 1.8, 1.1, 'dorm_bed', ['id (PK)', 'room_id (FK)', 'occupant_id (FK)', 'bed_label'], '#7F8C8D'),

    # 物联财务集群 (黄色)
    'Wallet': (6.5, 4.2, 1.8, 1.1, 'dorm_room_wallet', ['id (PK)', 'room_id (FK)', 'balance', 'status'], '#F1C40F'),
    'Meter_Elec': (6.5, 1.8, 1.8, 0.8, 'dorm_meter_electric', ['id (PK)', 'room_id (FK)', 'dev_phy_id'], '#F1C40F'),

    # 业务闭环集群 (红色/绿色)
    'Repair': (8.3, 7.3, 1.6, 1.3, 'biz_repair_order',
               ['id (PK)', 'room_id (FK)', 'applicant_id (FK)', 'status', 'cost'], '#E74C3C'),
    'Log': (8.3, 0.8, 1.6, 1.1, 'dorm_allocation_log',
            ['id (PK)', 'student_id (FK)', 'room_id (FK)', 'action_type', 'date'], '#2ECC71'),
    'Notice': (8.3, 4.8, 1.6, 0.8, 'sys_notice', ['id (PK)', 'title', 'content'], '#9B59B6'),
}

# 绘制所有表格
for name, (x, y, w, h, title, cols, color) in tables.items():
    draw_table(ax, x, y, w, h, title, cols, color)


# 定义连接线函数 (使用多色清晰区分)
def draw_line(p1, p2, label="", color="#5D6D7E", lw=1.2, arrow='->'):
    ax.annotate('', xy=p2, xytext=p1, arrowprops=dict(arrowstyle=arrow, lw=lw, color=color, alpha=0.9))
    mid_x, mid_y = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ax.text(mid_x, mid_y, label, fontsize=7, color=color, backgroundcolor='white', fontweight='bold', alpha=0.9)


# 核心关联关系连线 (清晰明了)

# 人员 <-> 画像簇
draw_line((1.4, 8.3), (1.4, 5.5), "1:1 强绑定", color="#2980B9", lw=2)
draw_line((0.9, 8.1), (0.9, 3.6), "N:1 归属", color="#2980B9")

# 资源拓扑簇
draw_line((4.4, 8.9), (4.4, 7.3), "1:N 包含", color="#34495E")
draw_line((4.4, 6.2), (4.4, 5.0), "1:N 包含", color="#34495E")
draw_line((4.4, 4.4), (4.4, 3.2), "1:N 包含", color="#34495E")
draw_line((4.4, 1.9), (4.4, 0.8), "1:N 包含", color="#34495E", lw=1.5)

# 财务/物联簇
draw_line((5.3, 2.5), (6.5, 3.7), "1:1 钱包", color="#F39C12", lw=1.5)
draw_line((5.3, 2.1), (6.5, 1.9), "1:1 电表", color="#D35400", lw=1.5)

# 业务集群连线 (红色工单)
draw_line((5.3, 2.9), (8.3, 6.5), "1:N 报修", color="#C0392B")
draw_line((2.3, 7.6), (8.3, 7.0), "1:N 申请", color="#C0392B")

# 业务集群连线 (绿色审计)
draw_line((2.3, 7.3), (8.3, 0.6), "1:N 轨迹", color="#27AE60")
draw_line((5.3, 1.5), (8.3, 0.4), "1:N 变动", color="#27AE60")

# 跨集群反向关联 (物理居住)
draw_line((3.5, 0.2), (0.7, 7.8), "N:1 居住", color="#8E44AD", lw=1.5)

plt.title("智慧宿舍管理系统全局超高清 E-R 关系图", fontsize=16, fontweight='bold', pad=25, color='#2C3E50')
plt.tight_layout()
# 保存为高清 PNG，dpi=300 足以满足论文打印要求
plt.savefig('dorm_global_er_diagram.png', dpi=300, bbox_inches='tight')
print("超高清全彩 ER Diagram 已保存为 dorm_global_er_diagram.png")