"""
冷库设备布局求解器
使用贪心算法 + 几何约束求解
"""
import json
import math
from typing import List, Tuple, Dict, Optional
from shapely.geometry import Polygon, Point, LineString, box
from shapely.affinity import rotate, translate
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np


class LayoutSolver:
    def __init__(self, boundary: List[List[float]], door: List[List[float]], 
                 is_open_inward: bool, items: Dict[str, List[float]]):
        """
        初始化布局求解器
        
        Args:
            boundary: 房间轮廓坐标点列表
            door: 门的两个端点坐标
            is_open_inward: 是否为内开门
            items: 物品字典 {name: [length, width]}
        """
        self.boundary_points = boundary
        self.boundary = Polygon(boundary)
        self.door_line = LineString(door)
        self.door_points = door
        self.is_open_inward = is_open_inward
        self.items = items
        
        # 计算门的宽度和禁区
        self.door_width = self.door_line.length
        self.door_forbidden_zone = self._create_door_forbidden_zone()
        
        # 存储已放置的物品
        self.placed_items = {}  # {name: {'center': (x, y), 'angle': 0/90, 'polygon': Polygon}}
        
        # 计算有效放置区域（房间 - 门禁区）
        self.valid_area = self.boundary.difference(self.door_forbidden_zone)
        
    def _create_door_forbidden_zone(self) -> Polygon:
        """创建门的禁区（门本身 + 内开门的扇形区域）"""
        door_p1, door_p2 = self.door_points
        
        # 门本身的缓冲区（门两侧各留50mm空间）
        door_buffer = self.door_line.buffer(50)
        
        if not self.is_open_inward:
            return door_buffer
        
        # 内开门：创建扇形禁区
        # 计算门的方向向量
        dx = door_p2[0] - door_p1[0]
        dy = door_p2[1] - door_p1[1]
        
        # 垂直于门的方向（向内）
        # 需要判断哪个方向是室内
        perp_x, perp_y = -dy, dx
        length = math.sqrt(perp_x**2 + perp_y**2)
        perp_x, perp_y = perp_x / length, perp_y / length
        
        # 创建扇形区域（门宽 x 门宽的正方形）
        radius = self.door_width
        
        # 扇形的圆心在门的中点
        center_x = (door_p1[0] + door_p2[0]) / 2
        center_y = (door_p1[1] + door_p2[1]) / 2
        
        # 创建扇形多边形（简化为矩形）
        fan_points = [
            door_p1,
            door_p2,
            [door_p2[0] + perp_x * radius, door_p2[1] + perp_y * radius],
            [door_p1[0] + perp_x * radius, door_p1[1] + perp_y * radius]
        ]
        
        fan_zone = Polygon(fan_points)
        return door_buffer.union(fan_zone)
    
    def _create_item_polygon(self, center: Tuple[float, float], 
                            length: float, width: float, 
                            angle: int) -> Polygon:
        """创建物品的多边形表示"""
        x, y = center
        
        if angle == 0:
            # 0度：length为x方向，width为y方向
            half_l, half_w = length / 2, width / 2
        else:  # 90度
            # 90度：旋转后，width为x方向，length为y方向
            half_l, half_w = width / 2, length / 2
        
        rect = box(x - half_l, y - half_w, x + half_l, y + half_w)
        return rect
    
    def _get_fridge_door_zone(self, center: Tuple[float, float], 
                              length: float, width: float, 
                              angle: int) -> Polygon:
        """获取冰箱开门边的禁区"""
        x, y = center
        clearance = 800  # 冰箱开门边前方留800mm空间
        
        if angle == 0:
            # 0度：假设length边是开门边（右侧）
            half_l, half_w = length / 2, width / 2
            door_zone = box(x + half_l, y - half_w, 
                          x + half_l + clearance, y + half_w)
        else:  # 90度
            # 90度：开门边在上方
            half_l, half_w = width / 2, length / 2
            door_zone = box(x - half_l, y + half_w, 
                          x + half_l, y + half_w + clearance)
        
        return door_zone
    
    def _check_collision(self, item_poly: Polygon, 
                        item_name: str = None,
                        check_fridge_door: bool = False,
                        fridge_door_zone: Polygon = None) -> bool:
        """
        检查碰撞
        
        Returns:
            True: 无碰撞，可以放置
            False: 有碰撞，不能放置
        """
        # 1. 检查是否完全在房间内
        if not self.boundary.contains(item_poly):
            return False
        
        # 2. 检查是否与门禁区重叠
        if item_poly.intersects(self.door_forbidden_zone):
            return False
        
        # 3. 检查是否与已放置物品碰撞
        for name, placed in self.placed_items.items():
            if item_poly.intersects(placed['polygon']):
                return False
            
            # 如果已放置的是冰箱，检查是否侵入其开门区
            if 'fridge' in name and placed.get('door_zone'):
                if item_poly.intersects(placed['door_zone']):
                    return False
        
        # 4. 如果当前物品是冰箱，检查其开门区是否与已放置物品碰撞
        if check_fridge_door and fridge_door_zone:
            for placed in self.placed_items.values():
                if fridge_door_zone.intersects(placed['polygon']):
                    return False
        
        return True
    
    def _get_wall_segments(self) -> List[LineString]:
        """获取所有墙边线段"""
        coords = list(self.boundary.exterior.coords)
        segments = []
        for i in range(len(coords) - 1):
            segments.append(LineString([coords[i], coords[i+1]]))
        return segments
    
    def _try_place_along_wall(self, item_name: str, length: float, width: float) -> Optional[Dict]:
        """尝试沿墙边放置物品"""
        wall_segments = self._get_wall_segments()
        is_fridge = 'fridge' in item_name.lower()
        
        # 尝试两种角度
        for angle in [0, 90]:
            # 对每条墙边
            for wall in wall_segments:
                wall_length = wall.length
                wall_coords = list(wall.coords)
                p1, p2 = wall_coords[0], wall_coords[1]
                
                # 计算墙的方向向量
                dx = p2[0] - p1[0]
                dy = p2[1] - p1[1]
                wall_len = math.sqrt(dx**2 + dy**2)
                dx, dy = dx / wall_len, dy / wall_len
                
                # 确定物品尺寸
                if angle == 0:
                    item_length, item_width = length, width
                else:
                    item_length, item_width = width, length
                
                # 沿墙边采样位置
                step = 50  # 每50mm采样一次
                safety_margin = 10  # 安全间隙，避免浮点数精度问题
                
                # 从墙边起点开始，留出安全间隙
                start_offset = item_length / 2 + safety_margin
                end_offset = wall_length - item_length / 2 - safety_margin
                
                if start_offset >= end_offset:
                    # 墙太短，放不下这个物品
                    continue
                
                num_samples = int((end_offset - start_offset) / step) + 1
                
                for i in range(num_samples):
                    t = start_offset + i * step
                    if t > end_offset:
                        break
                    
                    # 沿墙边的位置（物品中心）
                    wall_x = p1[0] + dx * t
                    wall_y = p1[1] + dy * t
                    
                    # 尝试两个垂直方向（因为不确定哪个是室内）
                    for perp_sign in [1, -1]:
                        perp_x, perp_y = -dy * perp_sign, dx * perp_sign
                        
                        # 向室内偏移（物品宽度的一半 + 安全间隙）
                        offset = item_width / 2 + safety_margin
                        center_x = wall_x + perp_x * offset
                        center_y = wall_y + perp_y * offset
                        
                        center = (center_x, center_y)
                        
                        # 检查中心点是否在房间内
                        if not self.boundary.contains(Point(center)):
                            continue
                        
                        # 创建物品多边形
                        item_poly = self._create_item_polygon(center, length, width, angle)
                        
                        # 必须完全在房间内
                        if not self.boundary.contains(item_poly):
                            continue
                        
                        # 如果是冰箱，创建开门区
                        fridge_door_zone = None
                        if is_fridge:
                            fridge_door_zone = self._get_fridge_door_zone(center, length, width, angle)
                        
                        # 检查碰撞
                        if self._check_collision(item_poly, item_name, is_fridge, fridge_door_zone):
                            result = {
                                'center': center,
                                'angle': angle,
                                'polygon': item_poly
                            }
                            if is_fridge:
                                result['door_zone'] = fridge_door_zone
                            return result
        
        return None
    
    def solve(self) -> Tuple[bool, Dict]:
        """
        求解布局问题
        
        Returns:
            (是否成功, 结果字典)
        """
        # 按优先级排序物品：冰箱 > 制冰机 > 大物品 > 小物品
        sorted_items = sorted(
            self.items.items(),
            key=lambda x: (
                0 if 'fridge' in x[0].lower() else
                1 if 'icemaker' in x[0].lower() else
                2,
                -(x[1][0] * x[1][1])  # 面积从大到小
            )
        )
        
        # 尝试放置每个物品
        for item_name, (length, width) in sorted_items:
            result = self._try_place_along_wall(item_name, length, width)
            
            if result is None:
                # 放置失败
                return False, {}
            
            self.placed_items[item_name] = result
        
        # 所有物品都成功放置
        output = {}
        for name, info in self.placed_items.items():
            output[name] = {
                'center': info['center'],
                'angle': info['angle']
            }
        
        return True, output
