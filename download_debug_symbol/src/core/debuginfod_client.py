"""
debuginfod客户端模块

实现debuginfod协议查询和下载功能。
"""

import os
import time
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
except ImportError:
    print("错误：缺少requests库")
    print("请安装：pip install requests")
    raise


class DebuginfodClient:
    """debuginfod客户端"""

    def __init__(self, servers: List[str], timeout: int = 30, max_retries: int = 3):
        self.servers = servers
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = self._create_session()
        self.logger = logging.getLogger(__name__)

    def _create_session(self):
        """创建HTTP会话，配置重试策略"""
        session = requests.Session()

        # 配置重试策略
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def query_build_id(self, build_id_hex: str) -> Optional[Dict]:
        """
        查询构建ID对应的调试符号

        Args:
            build_id_hex: 构建ID的十六进制字符串

        Returns:
            包含调试符号信息的字典，或None如果未找到
        """
        if not build_id_hex:
            self.logger.warning("构建ID为空")
            return None

        # debuginfod API路径
        paths = [
            f"/buildid/{build_id_hex}/debuginfo",
            f"/buildid/{build_id_hex}/executable",
            f"/buildid/{build_id_hex}/source",
        ]

        for server in self.servers:
            for path in paths:
                url = server.rstrip('/') + path
                try:
                    response = self.session.head(url, timeout=self.timeout)
                    if response.status_code == 200:
                        self.logger.debug(f"找到调试符号: {url}")
                        return {
                            'url': url,
                            'server': server,
                            'path': path,
                            'content_type': response.headers.get('Content-Type', ''),
                            'content_length': response.headers.get('Content-Length'),
                        }
                except requests.RequestException as e:
                    self.logger.debug(f"查询失败 {url}: {e}")
                    continue

        self.logger.warning(f"未找到构建ID {build_id_hex} 的调试符号")
        return None

    def download_debuginfo(self, build_id_hex: str, output_path: Path) -> Tuple[bool, Optional[str]]:
        """
        下载调试符号文件

        Args:
            build_id_hex: 构建ID的十六进制字符串
            output_path: 输出文件路径

        Returns:
            (成功标志, 错误消息)
        """
        # 查询调试符号URL
        debuginfo_info = self.query_build_id(build_id_hex)
        if not debuginfo_info:
            return False, f"未找到构建ID {build_id_hex} 的调试符号"

        url = debuginfo_info['url']
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            # 下载文件
            self.logger.info(f"下载调试符号: {url}")
            response = self.session.get(url, stream=True, timeout=self.timeout)

            if response.status_code != 200:
                return False, f"下载失败: HTTP {response.status_code}"

            # 获取文件大小
            total_size = int(response.headers.get('content-length', 0))

            # 写入文件
            with open(output_path, 'wb') as f:
                if total_size == 0:
                    f.write(response.content)
                else:
                    downloaded = 0
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)

            self.logger.info(f"调试符号已保存到: {output_path}")

            # 验证文件完整性
            if self._verify_download(output_path, response):
                return True, None
            else:
                return False, "文件完整性验证失败"

        except requests.RequestException as e:
            return False, f"下载失败: {e}"
        except IOError as e:
            return False, f"文件写入失败: {e}"

    def _verify_download(self, file_path: Path, response: requests.Response) -> bool:
        """验证下载的文件完整性"""
        try:
            # 检查文件大小
            file_size = file_path.stat().st_size
            content_length = int(response.headers.get('content-length', 0))

            if content_length > 0 and file_size != content_length:
                self.logger.warning(f"文件大小不匹配: 期望 {content_length}, 实际 {file_size}")
                return False

            # 计算文件哈希（可选）
            # 这里可以添加更复杂的验证逻辑
            return True

        except Exception as e:
            self.logger.warning(f"文件验证失败: {e}")
            return False

    def download_from_url(self, url: str, output_path: Path) -> Tuple[bool, Optional[str]]:
        """
        从指定URL下载文件

        Args:
            url: 文件URL
            output_path: 输出文件路径

        Returns:
            (成功标志, 错误消息)
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            self.logger.info(f"从URL下载: {url}")
            response = self.session.get(url, stream=True, timeout=self.timeout)

            if response.status_code != 200:
                return False, f"下载失败: HTTP {response.status_code}"

            # 写入文件
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            self.logger.info(f"文件已保存到: {output_path}")
            return True, None

        except requests.RequestException as e:
            return False, f"下载失败: {e}"
        except IOError as e:
            return False, f"文件写入失败: {e}"

    def test_servers(self) -> Dict[str, bool]:
        """测试所有debuginfod服务器的可用性"""
        results = {}
        test_url = "/"

        for server in self.servers:
            url = server.rstrip('/') + test_url
            try:
                response = self.session.head(url, timeout=5)
                results[server] = response.status_code == 200
                self.logger.debug(f"服务器 {server} 测试: {'可用' if results[server] else '不可用'}")
            except requests.RequestException:
                results[server] = False
                self.logger.debug(f"服务器 {server} 测试: 不可用")

        return results

    def get_available_servers(self) -> List[str]:
        """获取可用的debuginfod服务器"""
        test_results = self.test_servers()
        return [server for server, available in test_results.items() if available]


if __name__ == '__main__':
    # 测试代码
    import sys

    if len(sys.argv) != 2:
        print("用法: python debuginfod_client.py <build_id_hex>")
        sys.exit(1)

    build_id_hex = sys.argv[1]

    # 使用默认服务器
    servers = [
        "https://debuginfod.elfutils.org/",
        "https://debuginfod.debian.net/",
        "https://debuginfod.archlinux.org/",
    ]

    client = DebuginfodClient(servers)

    # 测试服务器可用性
    print("测试服务器可用性...")
    available = client.get_available_servers()
    print(f"可用服务器: {available}")

    # 查询构建ID
    print(f"\n查询构建ID: {build_id_hex}")
    info = client.query_build_id(build_id_hex)

    if info:
        print("找到调试符号:")
        for key, value in info.items():
            print(f"  {key}: {value}")
    else:
        print("未找到调试符号")