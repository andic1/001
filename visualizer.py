"""
布局可视化模块
生成CAD风格的布局图
"""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Arc, FancyBboxPatch, Rectangle
import numpy as np
from typing import Dict, List


class LayoutVisualizer:
    def __init__(self, boundary: List[List[float]], door: List[List[float]], 
                 is_open_inward: bool):
        self.boundary = boundary
        self.door = door
        self.is_open_inward = is_open_inward
        
        # CAD风格配色
        self.colors = {
            'background': '#1a1a1a',
            'boundary': '#ffffff',
            'door': '#ff0000',
            'fridge': '#4a4a4a',
            'iceMaker': '#00ffff',
            'shelf': '#00ff00',
            'overShelf': '#00ffff',
            'text': '#00ff00',
            'grid': '#2a2a2a'
        }
    
    def plot(self, placed_items: Dict, output_file: str = None):
        """绘制布局图"""
        fig, ax = plt.subplots(figsize=(12, 10), facecolor=self.colors['background'])
        ax.set_facecolor(self.colors['background'])
        
        # 绘制房间轮廓
        boundary_x = [p[0] for p in self.boundary] + [self.boundary[0][0]]
        boundary_y = [p[1] for p in self.boundary] + [self.boundary[0][1]]
        ax.plot(boundary_x, boundary_y, color=self.colors['boundary'], 
                linewidth=2, zorder=1)
        
        # 绘制门
        door_x = [self.door[0][0], self.door[1][0]]
        door_y = [self.door[0][1], self.door[1][1]]
        ax.plot(door_x, door_y, color=self.colors['door'], 
                linewidth=3, zorder=2, label='门')
        
        # 绘制内开门的扇形
        if self.is_open_inward:
            door_width = np.sqrt((self.door[1][0] - self.door[0][0])**2 + 
                                (self.door[1][1] - self.door[0][1])**2)
            center_x = (self.door[0][0] + self.door[1][0]) / 2
            center_y = (self.door[0][1] + self.door[1][1]) / 2
            
            # 计算角度
            angle = np.degrees(np.arctan2(self.door[1][1] - self.door[0][1],
                                         self.door[1][0] - self.door[0][0]))
            
            arc = Arc((center_x, center_y), door_width * 2, door_width * 2,
                     angle=angle, theta1=0, theta2=90, 
                     color=self.colors['door'], linewidth=1.5, 
                     linestyle='--', zorder=2)
            ax.add_patch(arc)
        
        # 绘制已放置的物品
        for name, info in placed_items.items():
            center = info['center']
            angle = info['angle']
            poly = info['polygon']
            
            # 确定颜色
            if 'fridge' in name.lower():
                color = self.colors['fridge']
                edge_color = '#00ffff'
            elif 'icemaker' in name.lower():
                color = self.colors['iceMaker']
                edge_color = '#ffffff'
            elif 'shelf' in name.lower():
                color = self.colors['shelf']
                edge_color = '#00ff00'
            elif 'overshelf' in name.lower():
                color = self.colors['overShelf']
                edge_color = '#00ffff'
            else:
                color = '#666666'
                edge_color = '#ffffff'
            
            # 绘制物品矩形
            coords = list(poly.exterior.coords)
            poly_x = [p[0] for p in coords]
            poly_y = [p[1] for p in coords]
            ax.fill(poly_x, poly_y, color=color, alpha=0.7, 
                   edgecolor=edge_color, linewidth=1.5, zorder=3)
            
            # 绘制对角线（CAD风格）
            ax.plot([coords[0][0], coords[2][0]], 
                   [coords[0][1], coords[2][1]], 
                   color=edge_color, linewidth=0.5, alpha=0.5, zorder=4)
            ax.plot([coords[1][0], coords[3][0]], 
                   [coords[1][1], coords[3][1]], 
                   color=edge_color, linewidth=0.5, alpha=0.5, zorder=4)
            
            # 绘制中心点
            ax.plot(center[0], center[1], '+', color='#ffff00', 
                   markersize=10, markeredgewidth=2, zorder=5)
            
            # 添加文字标注
            ax.text(center[0], center[1] - 150, name, 
                   color=self.colors['text'], fontsize=8, 
                   ha='center', va='top', zorder=6,
                   bbox=dict(boxstyle='round,pad=0.3', 
                           facecolor=self.colors['background'], 
                           edgecolor=self.colors['text'], 
                           alpha=0.7))
            
            # 如果是冰箱，绘制开门区
            if 'fridge' in name.lower() and 'door_zone' in info:
                door_zone = info['door_zone']
                dz_coords = list(door_zone.exterior.coords)
                dz_x = [p[0] for p in dz_coords]
                dz_y = [p[1] for p in dz_coords]
                ax.plot(dz_x, dz_y, color=self.colors['door'], 
                       linewidth=1, linestyle='--', alpha=0.5, zorder=2)
        
        # 设置坐标轴
        ax.set_aspect('equal')
        ax.grid(True, color=self.colors['grid'], linestyle='-', 
               linewidth=0.5, alpha=0.3)
        ax.tick_params(colors=self.colors['text'])
        
        # 设置标题
        plt.title('冷库设备布局图', color=self.colors['text'], 
                 fontsize=14, pad=20)
        
        # 保存或显示
        if output_file:
            plt.savefig(output_file, dpi=300, facecolor=self.colors['background'],
                       bbox_inches='tight')
            print(f"布局图已保存到: {output_file}")
        else:
            plt.show()
        
        plt.close()
