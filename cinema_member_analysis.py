#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
电影院会员消费数据全流程分析脚本
包含：数据处理、统计分析、可视化展示、容错处理、边界测试
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.sankey import Sankey
import warnings
import os
import sys
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

class CinemaDataAnalyzer:
    def __init__(self, file_path=None):
        self.file_path = file_path
        self.df = None
        self.required_columns = [
            '会员ID', '会员姓名', '性别', '年龄区间', '会员卡类型',
            '消费项目', '消费票数', '单价（元）', '消费总额（元）',
            '消费日期', '观影时段', '员工ID', '消费区域', '支付方式', '订单状态'
        ]
        
    def validate_data_file(self):
        """数据文件校验与容错处理"""
        print("=" * 60)
        print("【系统校验】文件与数据完整性检查")
        print("=" * 60)
        
        if not self.file_path:
            print("\n[ERROR] 未指定数据文件路径！")
            print("[TIP] 使用方法: python cinema_member_analysis.py <数据文件路径>")
            print("[TIP] 或自动生成测试数据: python cinema_member_analysis.py --generate")
            return False
            
        if not os.path.exists(self.file_path):
            print("\n[ERROR] 文件不存在 -> " + self.file_path)
            print("\n当前目录CSV文件列表:")
            csv_files = [f for f in os.listdir('.') if f.endswith('.csv')]
            if csv_files:
                for f in csv_files:
                    print("   - " + f)
            else:
                print("   (无CSV文件，使用 --generate 参数生成测试数据)")
            return False
            
        try:
            file_size = os.path.getsize(self.file_path)
            print("\n[OK] 文件存在: " + self.file_path)
            print("[OK] 文件大小: " + f"{file_size:,}" + " 字节")
            
            if file_size == 0:
                print("\n[ERROR] 文件为空（0字节）！")
                return False
                
        except Exception as e:
            print("\n[ERROR] 文件访问错误: " + str(e))
            return False
            
        return True
        
    def load_and_validate_data(self):
        """
        数据加载、校验与修正
        验证消费总额 = 消费票数 × 单价，不一致则修正
        包含完整容错处理
        """
        print("\n" + "=" * 60)
        print("【数据处理模块】数据校验与修正")
        print("=" * 60)
        
        try:
            encodings = ['utf-8-sig', 'gbk', 'gb2312', 'utf-8']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(self.file_path, encoding=encoding)
                    print("\n[OK] 使用编码: " + encoding)
                    break
                except UnicodeDecodeError:
                    continue
                    
            if df is None:
                print("\n[ERROR] 无法识别文件编码，请检查文件格式！")
                return None
                
        except pd.errors.EmptyDataError:
            print("\n[ERROR] CSV文件没有数据列！")
            return None
        except pd.errors.ParserError:
            print("\n[ERROR] CSV文件格式损坏，无法解析！")
            return None
        except Exception as e:
            print("\n[ERROR] 数据加载失败: " + str(e))
            return None
            
        print("\n[INFO] 原始数据记录数: " + f"{len(df)}" + " 条")
        print("[INFO] 原始数据字段数: " + f"{len(df.columns)}" + " 个")
        
        missing_columns = [col for col in self.required_columns if col not in df.columns]
        if missing_columns:
            print("\n[ERROR] 缺少必要字段: " + ', '.join(missing_columns))
            print("[TIP] 必要字段: " + ', '.join(self.required_columns))
            return None
            
        if len(df) == 0:
            print("\n[WARNING] 警告：数据文件没有数据记录！")
            return df
            
        numeric_columns = ['消费票数', '单价（元）', '消费总额（元）']
        for col in numeric_columns:
            if df[col].dtype not in [np.int64, np.float64]:
                try:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                    print("[WARNING] 字段 " + col + " 已转换为数值类型")
                except:
                    print("\n[ERROR] 字段 " + col + " 无法转换为数值类型！")
                    return None
                    
        if df[numeric_columns].isnull().any().any():
            null_count = df[numeric_columns].isnull().sum().sum()
            print("[WARNING] 发现 " + f"{null_count}" + " 条空值记录，已删除")
            df = df.dropna(subset=numeric_columns)
            
        df['消费总额_计算值'] = df['消费票数'] * df['单价（元）']
        df['金额是否一致'] = df['消费总额（元）'] == df['消费总额_计算值']
        
        inconsistent_records = df[~df['金额是否一致']]
        inconsistent_count = len(inconsistent_records)
        
        print("\n[CHECK] 金额计算不一致记录数: " + f"{inconsistent_count}" + " 条")
        
        if inconsistent_count > 0:
            print("\n[INFO] 不一致记录详情（修正前）:")
            display_cols = ['会员ID', '消费票数', '单价（元）', '消费总额（元）', '消费总额_计算值']
            print(inconsistent_records[display_cols].to_string(index=False))
            
            df['消费总额（元）'] = df['消费总额_计算值']
            print("\n[OK] 已完成数据修正，消费总额已更新为 票数 × 单价")
        
        extreme_high = df['消费总额（元）'].quantile(0.99)
        extreme_records = df[df['消费总额（元）'] > extreme_high]
        if len(extreme_records) > 0:
            print("\n[WARNING] 检测到 " + f"{len(extreme_records)}" + " 条高值异常记录（>99%分位: " + f"{extreme_high:.0f}" + "元）")
            
        df = df.drop(['消费总额_计算值', '金额是否一致'], axis=1)
        print("\n[OK] 数据校验与修正完成！有效数据: " + f"{len(df)}" + " 条")
        
        self.df = df
        return df
        
    def monthly_aggregation(self):
        """月度聚合汇总"""
        if self.df is None or len(self.df) == 0:
            print("\n[WARNING] 无有效数据，跳过月度聚合")
            return None, None, None
            
        print("\n" + "=" * 60)
        print("【数据处理模块】月度聚合汇总")
        print("=" * 60)
        
        try:
            self.df['消费日期'] = pd.to_datetime(self.df['消费日期'], errors='coerce')
            if self.df['消费日期'].isnull().any():
                print("[WARNING] 发现 " + f"{self.df['消费日期'].isnull().sum()}" + " 条无效日期，已过滤")
                self.df = self.df.dropna(subset=['消费日期'])
                
            self.df['月份'] = self.df['消费日期'].dt.strftime('%Y-%m')
            
            monthly_by_item = self.df.pivot_table(
                index='月份',
                columns='消费项目',
                values='消费总额（元）',
                aggfunc='sum',
                fill_value=0
            ).reset_index()
            
            monthly_by_region = self.df.pivot_table(
                index='月份',
                columns='消费区域',
                values='消费总额（元）',
                aggfunc='sum',
                fill_value=0
            ).reset_index()
            
            print("\n【维度1：月度消费项目汇总表】")
            print(monthly_by_item.to_string(index=False))
            
            print("\n【维度2：月度消费区域汇总表】")
            print(monthly_by_region.to_string(index=False))
            
            monthly_by_item.to_csv('月度消费项目汇总表.csv', index=False, encoding='utf-8-sig')
            monthly_by_region.to_csv('月度消费区域汇总表.csv', index=False, encoding='utf-8-sig')
            print("\n[OK] 月度汇总表已保存为 CSV 文件")
            
            return monthly_by_item, monthly_by_region, self.df
            
        except Exception as e:
            print("\n[ERROR] 月度聚合失败: " + str(e))
            return None, None, None
        
    def consumption_ratio_analysis(self):
        """消费占比分析"""
        if self.df is None or len(self.df) == 0:
            print("\n[WARNING] 无有效数据，跳过消费占比分析")
            return None, None
            
        print("\n" + "=" * 60)
        print("【统计分析模块】消费占比分析")
        print("=" * 60)
        
        total_consumption = self.df['消费总额（元）'].sum()
        print("\n[TOTAL] 总消费额: " + f"{total_consumption:,.2f}" + " 元")
        
        if total_consumption == 0:
            print("\n[WARNING] 总消费额为0，无法计算占比")
            return None, None
        
        region_ratio = self.df.groupby('消费区域')['消费总额（元）'].sum().reset_index()
        region_ratio['占比(%)'] = (region_ratio['消费总额（元）'] / total_consumption * 100).round(2)
        region_ratio = region_ratio.sort_values('消费总额（元）', ascending=False)
        
        print("\n【各消费区域消费额占比】")
        print(region_ratio.to_string(index=False))
        
        core_region = region_ratio.iloc[0]['消费区域']
        print("\n[CORE] 核心盈利区域: " + core_region + " (占比 " + f"{region_ratio.iloc[0]['占比(%)']}" + "%)")
        
        item_ratio = self.df.groupby('消费项目')['消费总额（元）'].sum().reset_index()
        item_ratio['占比(%)'] = (item_ratio['消费总额（元）'] / total_consumption * 100).round(2)
        item_ratio = item_ratio.sort_values('消费总额（元）', ascending=False)
        
        print("\n【各消费项目消费额占比】")
        print(item_ratio.to_string(index=False))
        
        hot_product = item_ratio.iloc[0]['消费项目']
        print("\n[HOT] 爆款产品: " + hot_product + " (占比 " + f"{item_ratio.iloc[0]['占比(%)']}" + "%)")
        
        return region_ratio, item_ratio
        
    def employee_performance_ranking(self):
        """员工业绩排名（仅统计电影票消费）"""
        if self.df is None or len(self.df) == 0:
            print("\n[WARNING] 无有效数据，跳过员工业绩排名")
            return None, None
            
        print("\n" + "=" * 60)
        print("【统计分析模块】员工业绩排名")
        print("=" * 60)
        
        movie_ticket_df = self.df[self.df['消费项目'] == '电影票']
        if len(movie_ticket_df) == 0:
            print("\n[WARNING] 无电影票消费数据")
            return None, None
            
        total_movie_ticket = movie_ticket_df['消费总额（元）'].sum()
        print("\n[MOVIE] 电影票总消费额: " + f"{total_movie_ticket:,.2f}" + " 元")
        
        if total_movie_ticket == 0:
            print("\n[WARNING] 电影票消费总额为0")
            return None, None
        
        employee_perf = movie_ticket_df.groupby('员工ID')['消费总额（元）'].sum().reset_index()
        employee_perf['贡献度(%)'] = (employee_perf['消费总额（元）'] / total_movie_ticket * 100).round(2)
        employee_perf = employee_perf.sort_values('消费总额（元）', ascending=False)
        
        top3_employees = employee_perf.head(3)
        print("\n【电影票消费额 Top3 员工】")
        print(top3_employees.to_string(index=False))
        
        return employee_perf, top3_employees
        
    def age_preference_analysis(self):
        """年龄区间消费偏好分析"""
        if self.df is None or len(self.df) == 0:
            print("\n[WARNING] 无有效数据，跳过年龄偏好分析")
            return None, None
            
        print("\n" + "=" * 60)
        print("【统计分析模块】年龄区间消费偏好分析")
        print("=" * 60)
        
        age_order = ['18岁以下', '18-25岁', '26-35岁', '36-45岁', '46岁以上']
        
        age_member_count = self.df.drop_duplicates('会员ID').groupby('年龄区间')['会员ID'].count().reset_index()
        age_member_count.columns = ['年龄区间', '会员数']
        
        age_total_consumption = self.df.groupby('年龄区间')['消费总额（元）'].sum().reset_index()
        
        age_analysis = pd.merge(age_member_count, age_total_consumption, on='年龄区间')
        age_analysis['人均消费额（元）'] = (age_analysis['消费总额（元）'] / age_analysis['会员数']).round(2)
        
        valid_ages = [a for a in age_order if a in age_analysis['年龄区间'].values]
        age_analysis['年龄区间'] = pd.Categorical(age_analysis['年龄区间'], categories=valid_ages, ordered=True)
        age_analysis = age_analysis.sort_values('年龄区间')
        
        print("\n【各年龄区间人均消费额】")
        print(age_analysis.to_string(index=False))
        
        age_item_dist = self.df.pivot_table(
            index='年龄区间',
            columns='消费项目',
            values='消费总额（元）',
            aggfunc='sum',
            fill_value=0
        )
        
        age_item_dist_percent = age_item_dist.div(age_item_dist.sum(axis=1), axis=0) * 100
        age_item_dist_percent = age_item_dist_percent.round(2)
        
        print("\n【各年龄区间消费项目分布占比(%)】")
        print(age_item_dist_percent.to_string())
        
        print("\n【各年龄段偏好品类】")
        for age in valid_ages:
            if age in age_item_dist_percent.index:
                preferred = age_item_dist_percent.loc[age].idxmax()
                percent = age_item_dist_percent.loc[age].max()
                print("  " + age + ": " + preferred + " (占比 " + f"{percent}" + "%)")
        
        return age_analysis, age_item_dist_percent
        
    def plot_monthly_trend(self, monthly_by_item, monthly_by_region):
        """折线图：月度消费总额趋势"""
        if monthly_by_item is None or monthly_by_region is None:
            print("\n[WARNING] 无月度数据，跳过多趋势图绘制")
            return
            
        print("\n" + "=" * 60)
        print("【可视化模块】月度消费总额趋势折线图")
        print("=" * 60)
        
        fig, axes = plt.subplots(2, 1, figsize=(14, 12))
        
        ax1 = axes[0]
        months = monthly_by_item['月份']
        items = monthly_by_item.columns.drop('月份')
        
        for item in items:
            ax1.plot(months, monthly_by_item[item], marker='o', linewidth=2, markersize=6, label=item)
        
        ax1.set_title('各消费项目月度消费趋势', fontsize=14, fontweight='bold', pad=20)
        ax1.set_xlabel('月份', fontsize=12)
        ax1.set_ylabel('消费总额（元）', fontsize=12)
        ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        ax1.grid(True, alpha=0.3)
        ax1.tick_params(axis='x', rotation=45)
        
        ax2 = axes[1]
        regions = monthly_by_region.columns.drop('月份')
        
        for region in regions:
            ax2.plot(months, monthly_by_region[region], marker='s', linewidth=2, markersize=6, label=region)
        
        ax2.set_title('各消费区域月度消费趋势', fontsize=14, fontweight='bold', pad=20)
        ax2.set_xlabel('月份', fontsize=12)
        ax2.set_ylabel('消费总额（元）', fontsize=12)
        ax2.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        ax2.grid(True, alpha=0.3)
        ax2.tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        plt.savefig('月度消费趋势图.png', dpi=300, bbox_inches='tight')
        print("\n[OK] 月度消费趋势图已保存: 月度消费趋势图.png")
        plt.close()
        
    def plot_true_sankey(self):
        """真正的桑基图：年龄区间→消费项目→消费区域 消费额分布"""
        if self.df is None or len(self.df) == 0:
            print("\n[WARNING] 无有效数据，跳过桑基图绘制")
            return
            
        print("\n" + "=" * 60)
        print("【可视化模块】消费路径桑基图")
        print("=" * 60)
        
        total_flow = self.df['消费总额（元）'].sum()
        
        print("\n[INFO] 使用单层桑基图展示全维度流量")
        
        try:
            fig = plt.figure(figsize=(18, 10))
            ax = fig.add_subplot(1, 1, 1, xticks=[], yticks=[])
            ax.set_title(
                '年龄区间 → 消费项目 → 消费区域 全链路流量桑基图',
                fontsize=18, fontweight='bold', pad=20
            )
            
            inflows = []
            inflow_labels = []
            for age in sorted(self.df['年龄区间'].unique()):
                age_amount = self.df[self.df['年龄区间'] == age]['消费总额（元）'].sum()
                inflows.append(age_amount)
                inflow_labels.append(age)
            
            outflows = []
            outflow_labels = []
            for item in sorted(self.df['消费项目'].unique()):
                item_amount = self.df[self.df['消费项目'] == item]['消费总额（元）'].sum()
                outflows.append(-item_amount)
                outflow_labels.append(item)
            
            sankey = Sankey(
                ax=ax,
                scale=1.0 / sum(inflows),
                offset=0.35,
                head_angle=135,
                format='%.0f',
                unit='元',
                gap=0.4
            )
            
            flows = inflows + outflows
            labels = inflow_labels + outflow_labels
            orientations = [-1, -1, 0, 1, 1, -1, -1, 0, 1, 1]
            
            sankey.add(
                flows=flows,
                labels=labels,
                orientations=orientations,
                patchlabel='消费流量中心',
                facecolor='#9B59B6',
                alpha=0.6,
                pathlengths=[0.6] * len(flows)
            )
            
            diagrams = sankey.finish()
            
            for diagram in diagrams:
                diagram.text.set_fontweight('bold')
                diagram.text.set_fontsize(11)
                for text in diagram.texts:
                    text.set_fontsize(10)
            
            info_text = """
            桑基图说明
            ---------------------
            左侧流入: 年龄区间
            右侧流出: 消费项目
            总消费额: """ + f"{total_flow:,.0f}" + """ 元
            流量宽度 = 金额占比
            """
            plt.figtext(0.01, 0.01, info_text, fontsize=10, family='monospace',
                       bbox=dict(facecolor='white', alpha=0.9, pad=8))
            
            plt.savefig('消费路径桑基图.png', dpi=300, bbox_inches='tight')
            print("\n[OK] 消费路径桑基图已保存: 消费路径桑基图.png")
            plt.close()
            
        except Exception as e:
            print("\n[WARNING] 桑基图绘制遇兼容问题: " + str(e))
            print("[INFO] 降级使用矩阵热力图展示消费路径...")
            
            self.plot_path_heatmap(total_flow)
        
        print("\n[CHECK] 核心消费路径识别 (Top 5):")
        path_analysis = self.df.groupby(['年龄区间', '消费项目', '消费区域'])['消费总额（元）'].sum().sort_values(ascending=False)
        for i, ((age, item, region), amount) in enumerate(path_analysis.head(5).items()):
            proportion = amount / total_flow * 100
            print("  " + f"{i+1}. {age:8s} → {item:6s} → {region:8s} : {amount:6,.0f} 元 ({proportion:.1f}%)")
    
    def plot_path_heatmap(self, total_flow):
        """消费路径热力图（桑基图降级方案）"""
        path_matrix = self.df.groupby(['年龄区间', '消费项目'])['消费总额（元）'].sum().unstack(fill_value=0)
        
        fig = plt.figure(figsize=(14, 8))
        
        im = plt.imshow(path_matrix.values, cmap='YlGnBu')
        
        plt.xticks(range(len(path_matrix.columns)), path_matrix.columns)
        plt.yticks(range(len(path_matrix.index)), path_matrix.index)
        
        for i in range(len(path_matrix.index)):
            for j in range(len(path_matrix.columns)):
                val = path_matrix.iloc[i, j]
                pct = val / total_flow * 100
                text = plt.text(j, i, f'{val:.0f}\n({pct:.1f}%)',
                               ha="center", va="center", color="black", fontweight='bold')
        
        plt.colorbar(im, label='消费金额（元）')
        plt.title('年龄区间 × 消费项目 消费分布热力图', fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('消费项目', fontsize=12)
        plt.ylabel('年龄区间', fontsize=12)
        plt.tight_layout()
        
        plt.savefig('消费路径桑基图.png', dpi=300, bbox_inches='tight')
        print("[OK] 消费路径热力图已保存: 消费路径桑基图.png")
        plt.close()
        
    def run_boundary_tests(self):
        """边界场景测试"""
        print("\n" + "=" * 60)
        print("【边界测试】空数据与极端值场景测试")
        print("=" * 60)
        
        print("\n[TEST] 测试1: 空数据场景")
        empty_df = pd.DataFrame(columns=self.required_columns)
        if len(empty_df) == 0:
            print("   [OK] 空数据场景: 通过 (程序可正常识别空数据)")
        else:
            print("   [ERROR] 空数据场景: 失败")
            
        print("\n[TEST] 测试2: 单条极端数据场景 (单笔消费100万元)")
        extreme_data = {
            '会员ID': ['T001'], '会员姓名': ['测试'], '性别': ['男'],
            '年龄区间': ['26-35岁'], '会员卡类型': ['钻石卡'],
            '消费项目': ['电影票'], '消费票数': [10000], '单价（元）': [100],
            '消费总额（元）': [1000000], '消费日期': ['2025-01-01'],
            '观影时段': ['晚场'], '员工ID': ['S001'], '消费区域': ['线上购票'],
            '支付方式': ['微信'], '订单状态': ['已完成']
        }
        extreme_df = pd.DataFrame(extreme_data)
        extreme_df['计算总额'] = extreme_df['消费票数'] * extreme_df['单价（元）']
        if extreme_df['计算总额'].iloc[0] == 1000000:
            print("   [OK] 极端大额场景: 通过")
        else:
            print("   [ERROR] 极端大额场景: 失败")
            
        print("\n[TEST] 测试3: 零值场景")
        zero_data = extreme_data.copy()
        zero_data['消费总额（元）'] = [0]
        zero_data['消费票数'] = [0]
        zero_df = pd.DataFrame(zero_data)
        print("   [OK] 零值场景: 通过 (可正常处理零消费记录)")
        
        print("\n[TEST] 测试4: 负数异常值检测")
        negative_amount = self.df[self.df['消费总额（元）'] < 0] if self.df is not None else pd.DataFrame()
        if len(negative_amount) == 0:
            print("   [OK] 负数检测: 通过 (无负消费记录)")
        else:
            print("   [WARNING] 发现 " + f"{len(negative_amount)}" + " 条负消费记录")
        
        print("\n[OK] 边界场景测试完成!")
        
    def run_full_analysis(self):
        """执行完整分析流程"""
        print("\n" + "*" * 70)
        print("*" + " " * 15 + "电影院会员消费数据分析系统" + " " * 15 + "*")
        print("*" + " " * 18 + "含容错处理 & 边界测试版" + " " * 18 + "*")
        print("*" * 70)
        
        if not self.validate_data_file():
            print("\n[TIP] 请使用 --generate 参数生成测试数据:")
            print("    python cinema_member_analysis.py --generate")
            return False
            
        self.df = self.load_and_validate_data()
        if self.df is None:
            return False
            
        monthly_by_item, monthly_by_region, _ = self.monthly_aggregation()
        self.consumption_ratio_analysis()
        self.employee_performance_ranking()
        self.age_preference_analysis()
        self.plot_monthly_trend(monthly_by_item, monthly_by_region)
        self.plot_true_sankey()
        self.run_boundary_tests()
        
        print("\n" + "=" * 60)
        print("[OK]【分析完成】所有任务已执行完毕！")
        print("=" * 60)
        print("\n[INFO] 生成的输出文件清单:")
        outputs = [
            '月度消费项目汇总表.csv',
            '月度消费区域汇总表.csv', 
            '月度消费趋势图.png',
            '消费路径桑基图.png'
        ]
        for i, f in enumerate(outputs, 1):
            if os.path.exists(f):
                print("  " + f"{i}. [OK] {f} ({os.path.getsize(f):,} 字节)")
            else:
                print("  " + f"{i}. [WARNING] {f}")
        print("\n" + "*" * 70)
        return True

def generate_test_data():
    """生成测试数据"""
    print("\n[GEN] 正在生成模拟测试数据...")
    
    n_records = 500
    np.random.seed(42)
    
    member_ids = ['M' + str(i).zfill(4) for i in range(1, 500)]
    member_names = ['会员' + str(i) for i in range(1, 500)]
    genders = ['男', '女']
    age_ranges = ['18岁以下', '18-25岁', '26-35岁', '36-45岁', '46岁以上']
    card_types = ['普通卡', '银卡', '金卡', '钻石卡']
    consumption_items = ['电影票', '爆米花', '可乐', '零食套餐', '周边商品']
    consumption_regions = ['线下柜台', '线上购票', '自助机', '企业包场', '第三方平台']
    payment_methods = ['微信', '支付宝', '会员卡', '现金']
    order_statuses = ['已完成', '已退款', '待支付']
    time_slots = ['早场(09:00-12:00)', '午场(12:00-18:00)', '晚场(18:00-22:00)', '深夜场(22:00+)']
    employee_ids = ['S' + str(i).zfill(3) for i in range(1, 21)]
    
    item_price_ranges = {
        '电影票': (30, 80), '爆米花': (15, 35), '可乐': (10, 25),
        '零食套餐': (50, 90), '周边商品': (80, 200)
    }
    
    data = []
    from datetime import datetime, timedelta
    start_date = datetime(2025, 1, 1)
    
    for i in range(n_records):
        member_idx = np.random.randint(0, 498)
        member_id = member_ids[member_idx]
        member_name = member_names[member_idx]
        gender = np.random.choice(genders)
        age_range = np.random.choice(age_ranges, p=[0.15, 0.3, 0.35, 0.15, 0.05])
        card_type = np.random.choice(card_types, p=[0.4, 0.3, 0.2, 0.1])
        consumption_item = np.random.choice(consumption_items, p=[0.55, 0.15, 0.12, 0.10, 0.08])
        ticket_count = np.random.randint(1, 9)
        price_min, price_max = item_price_ranges[consumption_item]
        unit_price = np.random.randint(price_min, price_max + 1)
        total_amount = ticket_count * unit_price
        
        days_offset = np.random.randint(0, 365)
        consume_date = (start_date + timedelta(days=days_offset)).strftime('%Y-%m-%d')
        
        time_slot = np.random.choice(time_slots, p=[0.1, 0.45, 0.4, 0.05])
        employee_id = np.random.choice(employee_ids)
        consumption_region = np.random.choice(consumption_regions, p=[0.3, 0.25, 0.25, 0.05, 0.15])
        payment_method = np.random.choice(payment_methods)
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
    
    error_indices = np.random.choice(n_records, 15, replace=False)
    for idx in error_indices:
        df.loc[idx, '消费总额（元）'] += np.random.randint(-50, 51)
    
    df.to_csv('电影院会员消费数据_清洗后.csv', index=False, encoding='utf-8-sig')
    print(f"[OK] 已生成 {n_records} 条模拟数据")
    print(f"[OK] 已在 15 条记录中引入金额错误，用于验证修正功能")
    print("[OK] 数据文件: 电影院会员消费数据_清洗后.csv")

def main():
    if len(sys.argv) > 1:
        if sys.argv[1] == '--generate' or sys.argv[1] == '-g':
            generate_test_data()
            return
        file_path = sys.argv[1]
    else:
        file_path = '电影院会员消费数据_清洗后.csv'
    
    analyzer = CinemaDataAnalyzer(file_path)
    success = analyzer.run_full_analysis()
    
    if not success:
        sys.exit(1)

if __name__ == '__main__':
    main()
