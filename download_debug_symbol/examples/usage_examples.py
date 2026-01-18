#!/usr/bin/env python3
"""
使用示例

展示调试符号下载工具的各种用法。
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


def print_example(description, command):
    """打印使用示例"""
    print(f"\n{description}:")
    print(f"  {command}")


def main():
    """显示使用示例"""
    print("=" * 60)
    print("Linux动态链接库调试符号下载工具 - 使用示例")
    print("=" * 60)

    print("\n基本用法:")
    print_example(
        "递归下载二进制文件及其依赖库的调试符号（默认）",
        "python3 download_debug_symbols.py /usr/bin/ls"
    )
    print_example(
        "只下载主二进制文件的调试符号，不下载依赖库",
        "python3 download_debug_symbols.py /usr/bin/ls --no-recursive"
    )
    print_example(
        "从URL下载调试符号",
        "python3 download_debug_symbols.py --url https://example.com/debug.so"
    )

    print("\n输出选项:")
    print_example(
        "指定输出目录",
        "python3 download_debug_symbols.py /usr/bin/ls --output ./my_symbols"
    )
    print_example(
        "不验证下载的调试符号",
        "python3 download_debug_symbols.py /usr/bin/ls --no-verify"
    )

    print("\n配置选项:")
    print_example(
        "使用自定义配置文件",
        "python3 download_debug_symbols.py /usr/bin/ls --config custom_config.json"
    )
    print_example(
        "指定debuginfod服务器",
        "python3 download_debug_symbols.py /usr/bin/ls --debuginfod-server http://localhost:8002"
    )

    print("\n递归选项:")
    print_example(
        "设置递归下载的最大深度（默认启用递归）",
        "python3 download_debug_symbols.py /usr/bin/ls --depth 5"
    )

    print("\n输出控制:")
    print_example(
        "显示详细输出",
        "python3 download_debug_symbols.py /usr/bin/ls --verbose"
    )
    print_example(
        "静默模式，只显示错误",
        "python3 download_debug_symbols.py /usr/bin/ls --quiet"
    )

    print("\n帮助和版本:")
    print_example(
        "显示帮助信息",
        "python3 download_debug_symbols.py --help"
    )

    print("\n" + "=" * 60)
    print("实际使用场景示例:")
    print("=" * 60)

    print("\n1. 调试系统命令:")
    print("   python3 download_debug_symbols.py /bin/bash")
    print("   # 下载bash及其所有依赖库的调试符号（默认递归）")

    print("\n2. 调试自定义程序:")
    print("   python3 download_debug_symbols.py ./my_program --output ./debug_files")
    print("   # 下载自定义程序的调试符号到指定目录")

    print("\n3. 批量下载:")
    print("   # 创建脚本批量下载多个程序的调试符号")
    print("   for prog in ls cat grep; do")
    print("     python3 download_debug_symbols.py /usr/bin/$prog --quiet")
    print("   done")

    print("\n4. 使用自定义debuginfod服务器:")
    print("   python3 download_debug_symbols.py /usr/bin/ls \\")
    print("     --debuginfod-server https://internal-debuginfod.company.com/")

    print("\n" + "=" * 60)
    print("提示:")
    print("=" * 60)
    print("1. 首次使用前请安装依赖:")
    print("   pip install pyelftools requests tqdm colorama")
    print("\n2. 调试符号默认保存到 ./debug_symbols 目录")
    print("\n3. 使用 --verbose 选项查看详细下载过程")
    print("\n4. 网络问题可调整超时和重试配置")


if __name__ == '__main__':
    main()