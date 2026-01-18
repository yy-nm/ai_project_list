"""
输出处理器模块

管理用户界面、彩色输出、进度显示和日志。
"""

import sys
import logging
from typing import Dict, List, Optional
from datetime import datetime

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    HAS_COLORAMA = True
except ImportError:
    HAS_COLORAMA = False
    # 定义空颜色常量
    class Fore:
        RED = GREEN = YELLOW = BLUE = MAGENTA = CYAN = WHITE = RESET = ''
    class Style:
        BRIGHT = DIM = NORMAL = RESET_ALL = ''

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False


class OutputHandler:
    """输出处理器"""

    def __init__(self, log_level=logging.INFO):
        self.log_level = log_level
        self.setup_logging()
        self.download_stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'total_size': 0
        }

    def setup_logging(self):
        """设置日志配置"""
        logging.basicConfig(
            level=self.log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        self.logger = logging.getLogger(__name__)

    def colorize(self, text: str, color: str) -> str:
        """添加颜色到文本"""
        if HAS_COLORAMA and sys.stdout.isatty():
            return f"{color}{text}{Style.RESET_ALL}"
        return text

    def info(self, message: str):
        """显示信息消息"""
        colored_msg = self.colorize(message, Fore.GREEN)
        print(colored_msg)
        self.logger.info(message)

    def warning(self, message: str):
        """显示警告消息"""
        colored_msg = self.colorize(f"警告: {message}", Fore.YELLOW)
        print(colored_msg)
        self.logger.warning(message)

    def error(self, message: str):
        """显示错误消息"""
        colored_msg = self.colorize(f"错误: {message}", Fore.RED)
        print(colored_msg, file=sys.stderr)
        self.logger.error(message)

    def debug(self, message: str):
        """显示调试消息"""
        colored_msg = self.colorize(f"调试: {message}", Fore.CYAN)
        print(colored_msg)
        self.logger.debug(message)

    def progress(self, current: int, total: int, description: str = ""):
        """显示进度"""
        if HAS_TQDM and sys.stdout.isatty():
            # 使用tqdm显示进度条
            if not hasattr(self, '_pbar'):
                self._pbar = tqdm(total=total, desc=description, unit='文件')
            self._pbar.n = current
            self._pbar.refresh()
        else:
            # 简单文本进度
            percent = (current / total) * 100 if total > 0 else 0
            sys.stdout.write(f"\r{description}: {current}/{total} ({percent:.1f}%)")
            sys.stdout.flush()

            if current >= total:
                print()  # 换行

    def finish_progress(self):
        """完成进度显示"""
        if hasattr(self, '_pbar'):
            self._pbar.close()
            delattr(self, '_pbar')

    def update_stats(self, success: bool = True, size: int = 0):
        """更新下载统计"""
        self.download_stats['total'] += 1
        self.download_stats['total_size'] += size

        if success:
            self.download_stats['success'] += 1
        else:
            self.download_stats['failed'] += 1

    def show_summary(self, result: Optional[Dict] = None):
        """显示结果摘要"""
        print("\n" + "="*50)
        print("下载完成摘要")
        print("="*50)

        if result:
            stats = result.get('stats', self.download_stats)
        else:
            stats = self.download_stats

        total = stats['total']
        success = stats['success']
        failed = stats['failed']
        skipped = stats.get('skipped', 0)
        total_size = stats['total_size']

        # 显示统计信息
        print(f"总计文件: {total}")
        print(f"成功下载: {self.colorize(str(success), Fore.GREEN)}")
        print(f"失败下载: {self.colorize(str(failed), Fore.RED)}")
        if skipped > 0:
            print(f"跳过文件: {self.colorize(str(skipped), Fore.YELLOW)}")

        # 显示文件大小
        if total_size > 0:
            size_str = self._format_size(total_size)
            print(f"总下载大小: {size_str}")

        # 显示输出目录
        if result and 'output_dir' in result:
            print(f"输出目录: {result['output_dir']}")

        # 显示时间
        print(f"完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        print("="*50)

        # 显示失败详情
        if result and 'failed_files' in result and result['failed_files']:
            print("\n失败文件详情:")
            for file_info in result['failed_files']:
                print(f"  - {file_info.get('path', '未知')}: {file_info.get('error', '未知错误')}")

    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} TB"

    def show_help(self, parser):
        """显示帮助信息"""
        parser.print_help()

    def show_examples(self):
        """显示使用示例"""
        examples = [
            "使用示例:",
            "  python3 download_debug_symbols.py /usr/bin/ls",
            "  python3 download_debug_symbols.py /usr/bin/ls --no-recursive",
            "  python3 download_debug_symbols.py --url https://example.com/debug.so",
            "  python3 download_debug_symbols.py /usr/bin/ls --output ./my_symbols",
            "  python3 download_debug_symbols.py /usr/bin/ls --debuginfod-server http://localhost:8002",
        ]

        print("\n" + "="*50)
        print("使用示例")
        print("="*50)
        for example in examples:
            print(example)
        print("="*50)


if __name__ == '__main__':
    # 测试输出处理器
    handler = OutputHandler()

    handler.info("这是一条信息消息")
    handler.warning("这是一条警告消息")
    handler.error("这是一条错误消息")
    handler.debug("这是一条调试消息")

    # 测试进度显示
    print("\n测试进度显示:")
    total = 10
    for i in range(total + 1):
        handler.progress(i, total, "下载中")
        import time
        time.sleep(0.1)
    handler.finish_progress()

    # 测试统计摘要
    handler.update_stats(success=True, size=1024)
    handler.update_stats(success=False, size=2048)
    handler.update_stats(success=True, size=512)
    handler.show_summary()