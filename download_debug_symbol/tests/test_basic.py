#!/usr/bin/env python3
"""
基本功能测试

测试工具的基本功能，包括依赖检查、参数解析等。
"""

import sys
import os
import tempfile
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.core.dependency_checker import check_dependencies
from src.core.elf_analyzer import ELFAnalyzer


def test_dependency_checker():
    """测试依赖检查器"""
    print("测试依赖检查器...")

    # 应该返回True（如果所有依赖都安装）
    result = check_dependencies()
    print(f"依赖检查结果: {result}")

    return result


def test_elf_analyzer():
    """测试ELF分析器"""
    print("\n测试ELF分析器...")

    # 创建一个简单的测试文件（不是真正的ELF文件，但可以测试错误处理）
    with tempfile.NamedTemporaryFile(suffix='.so', delete=False) as f:
        test_file = Path(f.name)
        f.write(b'NOT_AN_ELF_FILE')

    try:
        analyzer = ELFAnalyzer()

        # 测试无效文件
        result = analyzer.analyze(test_file)
        print(f"无效文件分析结果: {result}")

        # 应该返回None或空字典
        if result is None:
            print("✓ 无效文件正确处理")
        else:
            print("✗ 无效文件处理异常")
            return False

        return True

    finally:
        # 清理测试文件
        if test_file.exists():
            test_file.unlink()


def test_argument_parsing():
    """测试参数解析"""
    print("\n测试参数解析...")

    # 导入主脚本的解析函数
    from download_debug_symbols import parse_arguments

    # 测试帮助参数
    sys.argv = ['download_debug_symbols.py', '--help']
    try:
        args = parse_arguments()
        print("参数解析成功")
        return True
    except SystemExit:
        # --help会触发SystemExit
        print("✓ 帮助参数正确处理")
        return True
    except Exception as e:
        print(f"✗ 参数解析失败: {e}")
        return False


def test_output_handler():
    """测试输出处理器"""
    print("\n测试输出处理器...")

    from src.ui.output_handler import OutputHandler

    handler = OutputHandler()

    # 测试各种输出方法
    handler.info("测试信息消息")
    handler.warning("测试警告消息")
    handler.error("测试错误消息")

    # 测试进度显示
    print("测试进度显示...")
    total = 5
    for i in range(total + 1):
        handler.progress(i, total, "测试进度")

    handler.finish_progress()

    # 测试统计摘要
    handler.update_stats(success=True, size=1024)
    handler.update_stats(success=False, size=2048)
    handler.show_summary()

    print("✓ 输出处理器测试完成")
    return True


def main():
    """运行所有测试"""
    print("=" * 50)
    print("开始基本功能测试")
    print("=" * 50)

    tests = [
        ("依赖检查器", test_dependency_checker),
        ("ELF分析器", test_elf_analyzer),
        ("参数解析", test_argument_parsing),
        ("输出处理器", test_output_handler),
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
    print("测试结果摘要")
    print("=" * 50)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "通过" if result else "失败"
        print(f"{test_name}: {status}")
        if result:
            passed += 1

    print(f"\n总计: {passed}/{total} 通过")

    if passed == total:
        print("✓ 所有测试通过")
        return 0
    else:
        print("✗ 部分测试失败")
        return 1


if __name__ == '__main__':
    sys.exit(main())