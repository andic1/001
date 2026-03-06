"""
主程序入口
读取JSON文件，求解布局，输出结果
"""
import json
import sys
from pathlib import Path
from layout_solver import LayoutSolver
from visualizer import LayoutVisualizer


def load_input(json_file: str) -> dict:
    """加载输入JSON文件"""
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data


def solve_layout(input_file: str, output_json: str = None, output_image: str = None):
    """
    求解布局问题
    
    Args:
        input_file: 输入JSON文件路径
        output_json: 输出JSON文件路径（可选）
        output_image: 输出图片文件路径（可选）
    """
    print(f"\n{'='*60}")
    print(f"处理文件: {input_file}")
    print(f"{'='*60}\n")
    
    # 加载输入
    data = load_input(input_file)
    boundary = data['boundary']
    door = data['door']
    is_open_inward = data['isOpenInward']
    items = data['algoToPlace']
    
    print(f"房间轮廓点数: {len(boundary)}")
    print(f"门的位置: {door}")
    print(f"内开门: {'是' if is_open_inward else '否'}")
    print(f"待放置物品数: {len(items)}")
    print(f"\n物品清单:")
    for name, (length, width) in items.items():
        print(f"  - {name}: {length} x {width} mm")
    
    # 创建求解器
    solver = LayoutSolver(boundary, door, is_open_inward, items)
    
    # 求解
    print(f"\n开始求解...")
    success, result = solver.solve()
    
    # 输出结果
    if success:
        print(f"\n✓ 求解成功！所有物品均已放置。\n")
        print(f"放置结果:")
        print(f"{'-'*60}")
        
        output_data = {
            "feasible": True,
            "placements": {}
        }
        
        for name, info in result.items():
            center = info['center']
            angle = info['angle']
            print(f"{name}:")
            print(f"  中心坐标: ({center[0]:.2f}, {center[1]:.2f})")
            print(f"  旋转角度: {angle}°")
            print()
            
            output_data["placements"][name] = {
                "center": [round(center[0], 2), round(center[1], 2)],
                "angle": angle
            }
        
        # 保存JSON结果
        if output_json:
            with open(output_json, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            print(f"结果已保存到: {output_json}")
        
        # 生成可视化
        if output_image:
            print(f"\n生成可视化图...")
            visualizer = LayoutVisualizer(boundary, door, is_open_inward)
            visualizer.plot(solver.placed_items, output_image)
        
    else:
        print(f"\n✗ 求解失败：无法将所有物品放置到房间内。")
        output_data = {
            "feasible": False,
            "placements": {}
        }
        
        if output_json:
            with open(output_json, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*60}\n")
    return success, result


def main():
    """主函数"""
    # 处理所有示例文件
    example_files = ['example1.json', 'example2.json', 'example3.json', 'example4.json']
    
    for example_file in example_files:
        if not Path(example_file).exists():
            print(f"警告: 文件 {example_file} 不存在，跳过。")
            continue
        
        # 生成输出文件名
        base_name = Path(example_file).stem
        output_json = f"output_{base_name}.json"
        output_image = f"output_{base_name}.png"
        
        # 求解
        try:
            solve_layout(example_file, output_json, output_image)
        except Exception as e:
            print(f"错误: 处理 {example_file} 时发生异常: {e}")
            import traceback
            traceback.print_exc()
            continue


if __name__ == "__main__":
    main()
