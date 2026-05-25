import random
import pandas as pd
import os
from datetime import datetime

def generate_15_digit_numbers(count):
    """
    生成指定数量的15位随机数字

    Args:
        count (int): 要生成的数字数量

    Returns:
        list: 包含15位数字字符串的列表
    """
    numbers = []
    for _ in range(count):
        # 生成15位随机数字，确保第一位不是0
        first_digit = random.randint(1, 9)
        remaining_digits = ''.join([str(random.randint(0, 9)) for _ in range(11)])
        number = str(first_digit) + remaining_digits
        numbers.append(number)
    return numbers

def save_to_excel(numbers, filename=None):
    """
    将数字列表保存到Excel文件

    Args:
        numbers (list): 15位数字列表
        filename (str, optional): 文件名，如果不提供则使用时间戳
    """
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"15_digit_numbers_{timestamp}.xlsx"

    # 创建DataFrame
    urls = [f"https://huinantian-0gddty1oaa11779d-1327531447.tcloudbaseapp.com?id={number}" for number in numbers]
    df = pd.DataFrame({
        '序号': range(1, len(numbers) + 1),
        '15位数字': numbers,
        'URL链接': urls
    })

    # 确保输出目录存在
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(script_dir, "..", "file", "product")
    os.makedirs(output_dir, exist_ok=True)

    # 完整文件路径
    filepath = os.path.join(output_dir, filename)

    # 保存到Excel
    df.to_excel(filepath, index=False, engine='openpyxl')
    print(f"已成功生成 {len(numbers)} 个15位数字并保存到: {filepath}")
    return filepath

def main():
    """
    主函数：交互式生成15位数字并保存到Excel
    """
    print("=== 15位数字生成器 ===")

    try:
        # 获取用户输入
        count = int(input("请输入要生成的15位数字数量: "))

        if count <= 0:
            print("错误：数量必须大于0")
            return

        if count > 100000:
            confirm = input(f"您要生成 {count} 个数字，这可能需要一些时间。是否继续？(y/n): ")
            if confirm.lower() != 'y':
                print("操作已取消")
                return

        print(f"正在生成 {count} 个15位随机数字...")

        # 生成数字
        numbers = generate_15_digit_numbers(count)

        # 保存到Excel
        filepath = save_to_excel(numbers)

        # 显示前几个生成的数字作为预览
        preview_count = min(5, len(numbers))
        print(f"\n预览前 {preview_count} 个生成的数字:")
        for i in range(preview_count):
            print(f"{i+1}. {numbers[i]}")

        if len(numbers) > preview_count:
            print(f"... 还有 {len(numbers) - preview_count} 个数字")

    except ValueError:
        print("错误：请输入有效的数字")
    except KeyboardInterrupt:
        print("\n操作已被用户中断")
    except Exception as e:
        print(f"发生错误: {str(e)}")

if __name__ == "__main__":
    main()
