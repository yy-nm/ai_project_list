#!/usr/bin/env python3
"""
Linux动态链接库调试符号下载工具

支持通过debuginfod协议或直接URL下载调试符号。
支持递归下载依赖库的调试符号。

用法示例：
    python3 download_debug_symbols.py /path/to/binary          # 递归下载二进制文件及其依赖库的调试符号（默认）
    python3 download_debug_symbols.py /path/to/binary --no-recursive  # 只下载主二进制文件的调试符号
    python3 download_debug_symbols.py --url https://example.com/debug.so
"""

import sys
import os
import argparse
import json
import logging
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from core.dependency_checker import check_dependencies
from core.elf_analyzer import ELFAnalyzer
from core.downloader import DebugSymbolDownloader
from ui.output_handler import OutputHandler


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='下载Linux动态链接库的调试符号',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s /usr/bin/ls                    # 递归下载ls及其依赖库的调试符号（默认）
  %(prog)s /usr/bin/ls --no-recursive     # 只下载ls的调试符号，不下载依赖库
  %(prog)s /usr/bin/ls --depth 5          # 递归下载，设置最大深度为5
  %(prog)s --url https://example.com/debug.so  # 从URL下载调试符号
  %(prog)s --config custom_config.json    # 使用自定义配置文件
        """
    )

    # 输入选项
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        'binary',
        nargs='?',
        help='要下载调试符号的二进制文件路径'
    )
    input_group.add_argument(
        '--url',
        help='调试符号文件的直接URL地址'
    )

    # 下载选项
    parser.add_argument(
        '--recursive', '-r',
        action='store_true',
        default=True,
        help='递归下载所有依赖库的调试符号（默认启用）'
    )
    parser.add_argument(
        '--no-recursive',
        action='store_false',
        dest='recursive',
        help='禁用递归下载，只下载主二进制文件的调试符号'
    )
    parser.add_argument(
        '--depth', '-d',
        type=int,
        default=3,
        help='递归下载的最大深度（默认：3）'
    )

    # 输出选项
    parser.add_argument(
        '--output', '-o',
        help='调试符号输出目录（默认：./debug_symbols）'
    )
    parser.add_argument(
        '--no-verify',
        action='store_true',
        help='不验证下载的调试符号'
    )

    # 配置选项
    parser.add_argument(
        '--config',
        help='配置文件路径（默认：config/default_config.json）'
    )
    parser.add_argument(
        '--debuginfod-server',
        action='append',
        help='debuginfod服务器URL（可多次指定）'
    )

    # 其他选项
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='显示详细输出'
    )
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='静默模式，只显示错误'
    )

    return parser.parse_args()


def load_config(config_path=None):
    """加载配置文件"""
    if config_path is None:
        config_path = os.path.join(os.path.dirname(__file__), 'config', 'default_config.json')

    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f"警告：配置文件 {config_path} 不存在，使用默认配置")
        config = {}
    except json.JSONDecodeError as e:
        print(f"错误：配置文件 {config_path} 格式错误: {e}")
        sys.exit(1)

    return config


def main():
    """主函数"""
    # 解析命令行参数
    args = parse_arguments()

    # 检查依赖
    if not check_dependencies():
        sys.exit(1)

    # 加载配置
    config = load_config(args.config)

    # 更新配置
    if args.output:
        config['output_dir'] = args.output
    if args.debuginfod_server:
        config['debuginfod_servers'] = args.debuginfod_server
    config['recursive'] = args.recursive
    if args.recursive:
        config['recursive_depth'] = args.depth
    config['verify_symbols'] = not args.no_verify

    # 设置日志级别
    if args.quiet:
        log_level = logging.ERROR
    elif args.verbose:
        log_level = logging.DEBUG
    else:
        log_level = logging.INFO

    # 初始化输出处理器
    output_handler = OutputHandler(log_level=log_level)

    try:
        # 初始化下载器
        downloader = DebugSymbolDownloader(config, output_handler)

        if args.url:
            # 从URL下载
            output_handler.info(f"从URL下载调试符号: {args.url}")
            result = downloader.download_from_url(args.url, args.output)
        else:
            # 从二进制文件下载
            binary_path = Path(args.binary)
            if not binary_path.exists():
                output_handler.error(f"文件不存在: {binary_path}")
                sys.exit(1)

            output_handler.info(f"分析二进制文件: {binary_path}")

            # 分析ELF文件
            analyzer = ELFAnalyzer()
            elf_info = analyzer.analyze(binary_path)

            if not elf_info:
                output_handler.error(f"无法分析文件: {binary_path}")
                sys.exit(1)

            # 下载调试符号
            if args.recursive:
                result = downloader.download_recursive(binary_path, elf_info)
            else:
                result = downloader.download_single(binary_path, elf_info)

        # 显示结果摘要
        output_handler.show_summary(result)

        if result.get('success', False):
            sys.exit(0)
        else:
            sys.exit(1)

    except KeyboardInterrupt:
        output_handler.warning("\n操作被用户中断")
        sys.exit(130)
    except Exception as e:
        output_handler.error(f"发生错误: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()