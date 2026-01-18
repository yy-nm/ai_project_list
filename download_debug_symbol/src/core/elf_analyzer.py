"""
ELF文件分析模块

使用pyelftools库分析ELF文件，提取构建ID、依赖库等信息。
"""

import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

try:
    from elftools.elf.elffile import ELFFile
    from elftools.elf.sections import NoteSection
except ImportError:
    print("错误：缺少pyelftools库")
    print("请安装：pip install pyelftools")
    raise


class ELFAnalyzer:
    """ELF文件分析器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def analyze(self, file_path: Path) -> Optional[Dict]:
        """分析ELF文件，返回文件信息"""
        try:
            with open(file_path, 'rb') as f:
                elffile = ELFFile(f)
                return self._extract_elf_info(elffile, file_path)
        except Exception as e:
            self.logger.error(f"分析ELF文件失败 {file_path}: {e}")
            return None

    def _extract_elf_info(self, elffile: ELFFile, file_path: Path) -> Dict:
        """提取ELF文件信息"""
        info = {
            'path': str(file_path),
            'name': file_path.name,
            'type': self._get_elf_type(elffile),
            'machine': self._get_machine_type(elffile),
            'build_id': self._get_build_id(elffile),
            'dependencies': self._get_dependencies(elffile, file_path),
            'is_executable': elffile.header.e_type == 'ET_EXEC',
            'is_shared_lib': elffile.header.e_type == 'ET_DYN',
        }
        return info

    def _get_elf_type(self, elffile: ELFFile) -> str:
        """获取ELF类型"""
        elf_type = elffile.header.e_type
        if elf_type == 'ET_EXEC':
            return 'executable'
        elif elf_type == 'ET_DYN':
            return 'shared_library'
        elif elf_type == 'ET_REL':
            return 'relocatable'
        else:
            return f'unknown_{elf_type}'

    def _get_machine_type(self, elffile: ELFFile) -> str:
        """获取机器架构类型"""
        machine = elffile.header.e_machine
        if machine == 'EM_X86_64':
            return 'x86_64'
        elif machine == 'EM_AARCH64':
            return 'aarch64'
        elif machine == 'EM_386':
            return 'i386'
        elif machine == 'EM_ARM':
            return 'arm'
        else:
            return f'unknown_{machine}'

    def _get_build_id(self, elffile: ELFFile) -> Optional[str]:
        """获取构建ID（Build ID）"""
        build_id = None

        # 查找.note.gnu.build-id节
        for section in elffile.iter_sections():
            if isinstance(section, NoteSection):
                for note in section.iter_notes():
                    if note.n_type == 'NT_GNU_BUILD_ID':
                        build_id = note.n_desc
                        break
                if build_id:
                    break

        return build_id

    def _get_dependencies(self, elffile: ELFFile, file_path: Path) -> List[str]:
        """获取动态链接库依赖"""
        dependencies = []
        rpath = None
        runpath = None

        # 查找动态段
        for segment in elffile.iter_segments():
            if segment.header.p_type == 'PT_DYNAMIC':
                # 提取依赖、RPATH和RUNPATH
                for tag in segment.iter_tags():
                    tag_name = tag.entry.d_tag
                    if tag_name == 'DT_NEEDED':
                        dependencies.append(tag.needed)
                    elif tag_name == 'DT_RPATH':
                        rpath = tag.rpath
                    elif tag_name == 'DT_RUNPATH':
                        runpath = tag.runpath
                break

        # 尝试解析绝对路径
        resolved_deps = []
        for dep in dependencies:
            resolved = self._resolve_library_path(dep, file_path, rpath, runpath)
            if resolved:
                resolved_deps.append(resolved)

        return resolved_deps

    def _get_library_search_paths(self, binary_path: Path, rpath: Optional[str] = None, runpath: Optional[str] = None) -> List[str]:
        """获取库文件搜索路径，按照正确的查找顺序

        搜索顺序：
        1. RPATH（如果存在且RUNPATH不存在）
        2. LD_LIBRARY_PATH环境变量
        3. RUNPATH（如果存在）
        4. ld.so.cache（来自/etc/ld.so.conf）
        5. 默认系统库路径

        Args:
            binary_path: 二进制文件路径
            rpath: DT_RPATH值
            runpath: DT_RUNPATH值

        Returns:
            搜索路径列表
        """
        search_paths = []

        # 1. 处理RPATH/RUNPATH
        # 如果存在RUNPATH，则忽略RPATH
        rpaths_to_use = []
        if runpath:
            rpaths_to_use = runpath.split(':')
        elif rpath:
            rpaths_to_use = rpath.split(':')

        # 处理$ORIGIN变量，替换为二进制文件所在目录
        binary_dir = str(binary_path.parent)
        processed_rpaths = []
        for path in rpaths_to_use:
            if path:
                # 替换$ORIGIN或${ORIGIN}
                if '$ORIGIN' in path:
                    path = path.replace('$ORIGIN', binary_dir)
                elif '${ORIGIN}' in path:
                    path = path.replace('${ORIGIN}', binary_dir)
                processed_rpaths.append(path)

        search_paths.extend(processed_rpaths)

        # 2. LD_LIBRARY_PATH环境变量
        ld_library_path = os.environ.get('LD_LIBRARY_PATH', '')
        if ld_library_path:
            search_paths.extend(ld_library_path.split(':'))

        # 3. RUNPATH（如果存在）已经在第1步处理

        # 4. 系统库路径（来自ld.so.conf和ld.so.cache）
        system_paths = self._get_system_library_paths()
        search_paths.extend(system_paths)

        # 5. 默认路径（作为后备）
        default_paths = [
            '/lib',
            '/lib64',
            '/usr/lib',
            '/usr/lib64',
            '/usr/local/lib',
            '/usr/local/lib64',
        ]
        # 只添加不重复的路径
        for path in default_paths:
            if path not in search_paths:
                search_paths.append(path)

        # 移除空路径和重复项
        unique_paths = []
        for path in search_paths:
            if path and path not in unique_paths:
                unique_paths.append(path)

        return unique_paths

    def _get_system_library_paths(self) -> List[str]:
        """获取系统库路径（从/etc/ld.so.conf和ld.so.cache）"""
        system_paths = []

        try:
            # 尝试读取/etc/ld.so.conf
            if os.path.exists('/etc/ld.so.conf'):
                with open('/etc/ld.so.conf', 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            # 处理include指令
                            if line.startswith('include '):
                                pattern = line.split(' ', 1)[1]
                                import glob
                                for conf_file in glob.glob(pattern):
                                    try:
                                        with open(conf_file, 'r') as cf:
                                            for conf_line in cf:
                                                conf_line = conf_line.strip()
                                                if conf_line and not conf_line.startswith('#'):
                                                    system_paths.append(conf_line)
                                    except Exception:
                                        continue
                            else:
                                system_paths.append(line)

            # 尝试使用ldconfig -p获取缓存的库信息
            # 这可以提供更多准确的库位置
            try:
                result = subprocess.run(['ldconfig', '-p'], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    # 解析ldconfig输出，提取路径（可选）
                    # 这里我们只使用ld.so.conf中的路径，因为ldconfig -p输出的是库文件列表
                    pass
            except (subprocess.SubprocessError, FileNotFoundError):
                pass

        except Exception as e:
            self.logger.debug(f"读取系统库路径失败: {e}")

        return system_paths

    def _resolve_library_path(self, lib_name: str, binary_path: Path, rpath: Optional[str] = None, runpath: Optional[str] = None) -> Optional[str]:
        """解析库文件路径

        Args:
            lib_name: 库文件名（如 libc.so.6）
            binary_path: 二进制文件路径
            rpath: DT_RPATH 值（已废弃）
            runpath: DT_RUNPATH 值

        Returns:
            解析出的完整库文件路径，或None如果找不到
        """
        # 获取所有搜索路径，按照正确的查找顺序
        search_paths = self._get_library_search_paths(binary_path, rpath, runpath)

        # 搜索库文件
        for path in search_paths:
            if not path:  # 跳过空路径
                continue

            # 尝试直接路径
            lib_path = Path(path) / lib_name
            if lib_path.exists():
                return str(lib_path)

            # 尝试带版本号的库
            if '.so' in lib_name:
                base_name = lib_name.split('.so')[0]
                try:
                    for file in Path(path).glob(f"{base_name}.so*"):
                        if file.is_file():
                            # 检查是否是有效的ELF文件
                            try:
                                with open(file, 'rb') as f:
                                    # 简单检查文件头部
                                    if f.read(4) == b'\x7fELF':
                                        return str(file)
                            except Exception:
                                continue
                except Exception:
                    # glob可能失败（例如权限问题）
                    continue

        self.logger.warning(f"无法解析库路径: {lib_name}")
        return None

    def get_build_id_hex(self, build_id) -> str:
        """将构建ID转换为十六进制字符串"""
        if not build_id:
            return ''

        # 根据不同类型处理构建ID
        if isinstance(build_id, bytes):
            # 字节类型：转换为十六进制
            return build_id.hex()
        elif isinstance(build_id, str):
            # 字符串类型：检查是否已经是十六进制
            # 如果不是十六进制，可能需要转换为十六进制
            if all(c in '0123456789abcdefABCDEF' for c in build_id):
                # 已经是十六进制字符串
                return build_id.lower()
            else:
                # 可能是字节字符串，转换为十六进制
                try:
                    return build_id.encode('latin-1').hex()
                except:
                    # 尝试直接转换
                    return ''.join(f'{ord(c):02x}' for c in build_id)
        else:
            # 其他类型：尝试转换为字符串
            try:
                str_id = str(build_id)
                return self.get_build_id_hex(str_id)
            except:
                return ''

    def analyze_recursive(self, file_path: Path, max_depth: int = 3) -> Dict[str, Dict]:
        """递归分析所有依赖库"""
        analyzed = {}
        to_analyze = [(file_path, 0)]

        while to_analyze:
            current_path, depth = to_analyze.pop(0)

            # 跳过已分析的文件
            if str(current_path) in analyzed:
                continue

            # 分析当前文件
            info = self.analyze(current_path)
            if not info:
                continue

            analyzed[str(current_path)] = info

            # 如果未达到最大深度，分析依赖
            if depth < max_depth:
                for dep in info.get('dependencies', []):
                    dep_path = Path(dep)
                    if dep_path.exists() and str(dep_path) not in analyzed:
                        to_analyze.append((dep_path, depth + 1))

        return analyzed


if __name__ == '__main__':
    # 测试代码
    import sys

    if len(sys.argv) != 2:
        print("用法: python elf_analyzer.py <elf_file>")
        sys.exit(1)

    analyzer = ELFAnalyzer()
    info = analyzer.analyze(Path(sys.argv[1]))

    if info:
        print("ELF文件信息:")
        for key, value in info.items():
            if key == 'dependencies':
                print(f"  {key}:")
                for dep in value:
                    print(f"    - {dep}")
            elif key == 'build_id' and value:
                hex_id = analyzer.get_build_id_hex(value)
                print(f"  {key}: {hex_id}")
            else:
                print(f"  {key}: {value}")
    else:
        print("无法分析文件")