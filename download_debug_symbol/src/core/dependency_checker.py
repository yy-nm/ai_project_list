"""
依赖检查模块

检查系统Python版本和必需库是否满足要求。
"""

import sys
import importlib.util


def check_python_version():
    """检查Python版本"""
    required_version = (3, 8)
    current_version = sys.version_info[:2]

    if current_version < required_version:
        print(f"错误：需要Python {required_version[0]}.{required_version[1]}+，当前版本：{sys.version}")
        return False

    return True


def check_module(module_name, package_name=None):
    """检查模块是否可用"""
    if package_name is None:
        package_name = module_name

    spec = importlib.util.find_spec(module_name)
    if spec is None:
        print(f"错误：缺少必需模块 '{package_name}'")
        print(f"请安装：pip install {package_name}")
        return False
    return True


def check_dependencies():
    """检查所有依赖"""
    print("检查系统依赖...")

    # 检查Python版本
    if not check_python_version():
        return False

    # 必需模块列表
    required_modules = [
        ('elftools', 'pyelftools'),
        ('requests', 'requests'),
        ('tqdm', 'tqdm'),
        ('colorama', 'colorama'),
    ]

    all_ok = True
    for module_name, package_name in required_modules:
        if not check_module(module_name, package_name):
            all_ok = False

    if all_ok:
        print("✓ 所有依赖检查通过")
    else:
        print("\n请安装缺失的依赖后重试。")

    return all_ok


if __name__ == '__main__':
    # 直接运行进行依赖检查
    if check_dependencies():
        sys.exit(0)
    else:
        sys.exit(1)