#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成电影院会员消费模拟数据
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

np.random.seed(42)
random.seed(42)

n_records = 500

member_ids = [f'M{str(i).zfill(4)}' for i in range(1, 500)]
member_names = [f'会员{i}' for i in range(1, 500)]
genders = ['男', '女']
age_ranges = ['18岁以下', '18-25岁', '26-35岁', '36-45岁', '46岁以上']
card_types = ['普通卡', '银卡', '金卡', '钻石卡']
consumption_items = ['电影票', '爆米花', '可乐', '零食套餐', '周边商品']
consumption_regions = ['线下柜台', '线上购票', '自助机', '企业包场', '第三方平台']
payment_methods = ['微信', '支付宝', '会员卡', '现金']
order_statuses = ['已完成', '已退款', '待支付']
time_slots = ['早场(09:00-12:00)', '午场(12:00-18:00)', '晚场(18:00-22:00)', '深夜场(22:00+)']
employee_ids = [f'S{str(i).zfill(3)}' for i in range(1, 21)]

item_price_ranges = {
    '电影票': (30, 80),
    '爆米花': (15, 35),
    '可乐': (10, 25),
    '零食套餐': (50, 90),
    '周边商品': (80, 200)
}

data = []
start_date = datetime(2025, 1, 1)

for i in range(n_records):
    member_idx = random.randint(0, 498)
    member_id = member_ids[member_idx]
    member_name = member_names[member_idx]
    gender = random.choice(genders)
    age_range = np.random.choice(age_ranges, p=[0.15, 0.3, 0.35, 0.15, 0.05])
    card_type = np.random.choice(card_types, p=[0.4, 0.3, 0.2, 0.1])
    consumption_item = np.random.choice(consumption_items, p=[0.55, 0.15, 0.12, 0.10, 0.08])
    ticket_count = random.randint(1, 8)
    price_min, price_max = item_price_ranges[consumption_item]
    unit_price = random.randint(price_min, price_max)
    total_amount = ticket_count * unit_price
    
    days_offset = random.randint(0, 364)
    consume_date = (start_date + timedelta(days=days_offset)).strftime('%Y-%m-%d')
    
    time_slot = np.random.choice(time_slots, p=[0.1, 0.45, 0.4, 0.05])
    employee_id = random.choice(employee_ids)
    consumption_region = np.random.choice(consumption_regions, p=[0.3, 0.25, 0.25, 0.05, 0.15])
    payment_method = random.choice(payment_methods)
    order_status = np.random.choice(order_statuses, p=[0.85, 0.08, 0.07])
    
    data.append([
        member_id, member_name, gender, age_range, card_type,
        consumption_item, ticket_count, unit_price, total_amount,
        consume_date, time_slot, employee_id, consumption_region,
        payment_method, order_status
    ])

columns = [
    '会员ID', '会员姓名', '性别', '年龄区间', '会员卡类型',
    '消费项目', '消费票数', '单价（元）', '消费总额（元）',
    '消费日期', '观影时段', '员工ID', '消费区域', '支付方式', '订单状态'
]

df = pd.DataFrame(data, columns=columns)

error_indices = random.sample(range(n_records), 15)
for idx in error_indices:
    df.loc[idx, '消费总额（元）'] += random.randint(-50, 50)

df.to_csv('电影院会员消费数据_清洗后.csv', index=False, encoding='utf-8-sig')
print(f"已生成 {n_records} 条模拟数据")
print(f"已在 15 条记录中人为引入金额计算错误，用于验证数据修正功能")
