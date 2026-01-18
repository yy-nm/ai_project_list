#!/usr/bin/env python3
"""
集成测试

测试工具的整体功能，包括配置文件加载、模块集成等。
"""

import sys
import os
import json
import tempfile
from pathlib import Path
import shutil

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.core.downloader import DebugSymbolDownloader
from src.ui.output_handler import OutputHandler


def create_test_config():
    """创建测试配置文件"""
    config = {
        "debuginfod_servers": [
            "https://debuginfod.elfutils.org/",
        ],
        "max_retries": 1,
        "timeout": 10,
        "output_dir": "./test_debug_symbols",
        "recursive_depth": 2,
        "verify_symbols": False,  # 测试时不验证
        "parallel_downloads": 1
    }

    return config


def test_config_loading():
    """测试配置文件加载"""
    print("测试配置文件加载...")

    # 创建临时配置文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        config = create_test_config()
        json.dump(config, f)
        config_path = Path(f.name)

    try:
        # 测试配置加载
        from download_debug_symbols import load_config
        loaded_config = load_config(config_path)

        # 验证配置
        assert loaded_config['debuginfod_servers'] == config['debuginfod_servers']
        assert loaded_config['max_retries'] == config['max_retries']
        assert loaded_config['timeout'] == config['timeout']

        print("✓ 配置文件加载测试通过")
        return True

    except Exception as e:
        print(f"✗ 配置文件加载测试失败: {e}")
        return False

    finally:
        # 清理临时文件
        if config_path.exists():
            config_path.unlink()


def test_downloader_initialization():
    """测试下载器初始化"""
    print("\n测试下载器初始化...")

    try:
        config = create_test_config()
        output_handler = OutputHandler()

        # 初始化下载器
        downloader = DebugSymbolDownloader(config, output_handler)

        # 验证初始化结果
        assert downloader.config == config
        assert downloader.output_handler == output_handler
        assert downloader.output_dir.exists()

        print("✓ 下载器初始化测试通过")
        return True

    except Exception as e:
        print(f"✗ 下载器初始化测试失败: {e}")
        return False


def test_module_integration():
    """测试模块集成"""
    print("\n测试模块集成...")

    try:
        # 导入所有模块
        from src.core.dependency_checker import check_dependencies
        from src.core.elf_analyzer import ELFAnalyzer
        from src.core.debuginfod_client import DebuginfodClient
        from src.core.downloader import DebugSymbolDownloader
        from src.ui.output_handler import OutputHandler

        # 创建测试文件
        with tempfile.NamedTemporaryFile(suffix='.so', delete=False) as f:
            test_file = Path(f.name)
            # 写入一个简单的ELF文件头（无效但可以测试）
            f.write(b'\x7fELF\x02\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00')

        try:
            # 测试ELF分析器
            analyzer = ELFAnalyzer()
            elf_info = analyzer.analyze(test_file)
            print(f"ELF分析结果: {elf_info}")

            # 测试debuginfod客户端
            config = create_test_config()
            client = DebuginfodClient(
                servers=config['debuginfod_servers'],
                timeout=config['timeout'],
                max_retries=config['max_retries']
            )

            # 测试服务器可用性（可能失败，但应该不崩溃）
            try:
                available = client.get_available_servers()
                print(f"可用服务器: {available}")
            except Exception as e:
                print(f"服务器测试异常（正常）: {e}")

            # 测试输出处理器
            output_handler = OutputHandler()
            output_handler.info("集成测试信息")

            print("✓ 模块集成测试通过")
            return True

        finally:
            # 清理测试文件
            if test_file.exists():
                test_file.unlink()

    except Exception as e:
        print(f"✗ 模块集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_command_line_interface():
    """测试命令行接口"""
    print("\n测试命令行接口...")

    # 保存原始参数
    original_argv = sys.argv.copy()

    try:
        # 测试帮助命令
        sys.argv = ['download_debug_symbols.py', '--help']

        from download_debug_symbols import parse_arguments

        try:
            args = parse_arguments()
            # --help会触发SystemExit，所以这里不应该执行
            print("✗ 帮助命令测试失败：未触发SystemExit")
            return False
        except SystemExit:
            print("✓ 帮助命令测试通过")

        # 测试无效参数
        sys.argv = ['download_debug_symbols.py', '--invalid-arg']

        try:
            args = parse_arguments()
            print("✗ 无效参数测试失败：未触发异常")
            return False
        except SystemExit:
            print("✓ 无效参数测试通过")

        return True

    except Exception as e:
        print(f"✗ 命令行接口测试失败: {e}")
        return False

    finally:
        # 恢复原始参数
        sys.argv = original_argv


def cleanup_test_files():
    """清理测试文件"""
    test_dirs = [
        Path('./test_debug_symbols'),
        Path('./debug_symbols'),
    ]

    for test_dir in test_dirs:
        if test_dir.exists():
            try:
                shutil.rmtree(test_dir)
                print(f"清理目录: {test_dir}")
            except Exception as e:
                print(f"清理目录失败 {test_dir}: {e}")


def main():
    """运行集成测试"""
    print("=" * 50)
    print("开始集成测试")
    print("=" * 50)

    tests = [
        ("配置文件加载", test_config_loading),
        ("下载器初始化", test_downloader_initialization),
        ("模块集成", test_module_integration),
        ("命令行接口", test_command_line_interface),
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        try:
            result = test_func()
            results.append((test_name, result))
            status = "✓ 通过" if result else "✗ 失败"
            print(f"{test_name}: {status}")
        except Exception as e:
            print(f"✗ 测试异常: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))

    print("\n" + "=" * 50)
    print("集成测试结果摘要")
    print("=" * 50)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "通过" if result else "失败"
        print(f"{test_name}: {status}")
        if result:
            passed += 1

    print(f"\n总计: {passed}/{total} 通过")

    # 清理测试文件
    print("\n清理测试文件...")
    cleanup_test_files()

    if passed == total:
        print("✓ 所有集成测试通过")
        return 0
    else:
        print("✗ 部分集成测试失败")
        return 1


if __name__ == '__main__':
    sys.exit(main())