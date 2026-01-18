"""
下载器模块

整合ELF分析、debuginfod查询和下载功能。
"""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

from .elf_analyzer import ELFAnalyzer
from .debuginfod_client import DebuginfodClient
from ui.output_handler import OutputHandler


class DebugSymbolDownloader:
    """调试符号下载器"""

    def __init__(self, config: Dict, output_handler: OutputHandler):
        self.config = config
        self.output_handler = output_handler
        self.logger = logging.getLogger(__name__)

        # 初始化组件
        self.elf_analyzer = ELFAnalyzer()
        self.debuginfod_client = DebuginfodClient(
            servers=config.get('debuginfod_servers', []),
            timeout=config.get('timeout', 30),
            max_retries=config.get('max_retries', 3)
        )

        # 设置输出目录
        self.output_dir = Path(config.get('output_dir', './debug_symbols'))
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 下载统计
        self.stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'total_size': 0,
            'failed_files': []
        }

    def download_single(self, binary_path: Path, elf_info: Dict) -> Dict:
        """
        下载单个二进制文件的调试符号

        Args:
            binary_path: 二进制文件路径
            elf_info: ELF文件信息

        Returns:
            下载结果字典
        """
        self.logger.info(f"下载调试符号: {binary_path}")

        # 获取构建ID
        build_id = elf_info.get('build_id')
        if not build_id:
            error_msg = f"文件 {binary_path} 没有构建ID"
            self.output_handler.error(error_msg)
            self._record_failure(str(binary_path), error_msg)
            return self._create_result()

        build_id_hex = self.elf_analyzer.get_build_id_hex(build_id)
        self.logger.debug(f"构建ID: {build_id_hex}")

        # 生成输出文件名
        output_filename = self._generate_output_filename(binary_path, build_id_hex)
        output_path = self.output_dir / output_filename

        # 检查文件是否已存在
        if output_path.exists() and self.config.get('verify_symbols', True):
            if self._verify_existing_file(output_path, build_id_hex):
                self.output_handler.info(f"调试符号已存在: {output_path}")
                self.stats['skipped'] += 1
                return self._create_result()

        # 下载调试符号
        success, error_msg = self.debuginfod_client.download_debuginfo(
            build_id_hex, output_path
        )

        if success:
            file_size = output_path.stat().st_size
            self.output_handler.info(f"调试符号下载成功: {output_path} ({self._format_size(file_size)})")
            self.stats['success'] += 1
            self.stats['total_size'] += file_size
        else:
            self.output_handler.error(f"下载失败: {error_msg}")
            self._record_failure(str(binary_path), error_msg)

        self.stats['total'] += 1
        return self._create_result()

    def download_recursive(self, binary_path: Path, elf_info: Dict) -> Dict:
        """
        递归下载所有依赖库的调试符号

        Args:
            binary_path: 主二进制文件路径
            elf_info: 主二进制文件信息

        Returns:
            下载结果字典
        """
        max_depth = self.config.get('recursive_depth', 3)
        self.output_handler.info(f"递归下载调试符号（最大深度: {max_depth})")

        # 递归分析所有依赖
        all_files = self.elf_analyzer.analyze_recursive(binary_path, max_depth)
        total_files = len(all_files)

        self.output_handler.info(f"找到 {total_files} 个文件需要分析")

        # 下载所有文件的调试符号
        processed = set()
        current = 0

        for file_path_str, file_info in all_files.items():
            current += 1
            file_path = Path(file_path_str)

            # 跳过已处理的文件
            if file_path_str in processed:
                continue

            # 显示进度
            self.output_handler.progress(current, total_files, f"处理 {file_path.name}")

            # 下载调试符号
            result = self.download_single(file_path, file_info)
            processed.add(file_path_str)

        self.output_handler.finish_progress()
        return self._create_result()

    def download_from_url(self, url: str, output_dir: Optional[str] = None) -> Dict:
        """
        从URL下载调试符号文件

        Args:
            url: 调试符号文件的URL
            output_dir: 输出目录（可选）

        Returns:
            下载结果字典
        """
        if output_dir:
            self.output_dir = Path(output_dir)
            self.output_dir.mkdir(parents=True, exist_ok=True)

        # 从URL提取文件名
        filename = url.split('/')[-1]
        if not filename:
            filename = f"debug_symbol_{int(time.time())}.so"

        output_path = self.output_dir / filename

        # 下载文件
        success, error_msg = self.debuginfod_client.download_from_url(url, output_path)

        if success:
            file_size = output_path.stat().st_size
            self.output_handler.info(f"文件下载成功: {output_path} ({self._format_size(file_size)})")
            self.stats['success'] += 1
            self.stats['total_size'] += file_size
        else:
            self.output_handler.error(f"下载失败: {error_msg}")
            self._record_failure(url, error_msg)

        self.stats['total'] += 1
        return self._create_result()

    def _generate_output_filename(self, binary_path: Path, build_id_hex: str) -> str:
        """生成输出文件名"""
        if not build_id_hex:
            build_id_hex = "unknown"

        # 使用构建ID作为文件名的一部分
        filename = f"{binary_path.stem}.{build_id_hex[:16]}.debug"
        return filename

    def _verify_existing_file(self, file_path: Path, expected_build_id_hex: str) -> bool:
        """验证已存在的文件是否有效"""
        if not file_path.exists():
            return False

        try:
            # 检查文件是否损坏
            file_size = file_path.stat().st_size
            if file_size == 0:
                self.logger.warning(f"文件为空: {file_path}")
                return False

            # 这里可以添加更复杂的验证逻辑
            # 例如：检查文件是否是有效的ELF文件，构建ID是否匹配等
            return True

        except Exception as e:
            self.logger.warning(f"文件验证失败 {file_path}: {e}")
            return False

    def _record_failure(self, file_path: str, error_msg: str):
        """记录失败信息"""
        self.stats['failed'] += 1
        self.stats['failed_files'].append({
            'path': file_path,
            'error': error_msg
        })

    def _create_result(self) -> Dict:
        """创建结果字典"""
        return {
            'success': self.stats['failed'] == 0,
            'stats': self.stats.copy(),
            'output_dir': str(self.output_dir),
            'failed_files': self.stats['failed_files'].copy() if self.stats['failed_files'] else None
        }

    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} TB"

    def cleanup(self):
        """清理临时文件"""
        # 这里可以添加清理逻辑
        pass


if __name__ == '__main__':
    # 测试代码
    import json
    import sys

    if len(sys.argv) != 2:
        print("用法: python downloader.py <binary_file>")
        sys.exit(1)

    binary_path = Path(sys.argv[1])

    # 加载默认配置
    config_path = Path(__file__).parent.parent.parent / 'config' / 'default_config.json'
    with open(config_path, 'r') as f:
        config = json.load(f)

    # 初始化
    from ui.output_handler import OutputHandler
    output_handler = OutputHandler()

    downloader = DebugSymbolDownloader(config, output_handler)

    # 分析ELF文件
    analyzer = ELFAnalyzer()
    elf_info = analyzer.analyze(binary_path)

    if elf_info:
        # 下载调试符号
        result = downloader.download_single(binary_path, elf_info)
        print(f"\n下载结果: {result}")
    else:
        print("无法分析文件")