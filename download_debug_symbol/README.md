# Linux动态链接库调试符号下载工具

一个简单的Python命令行工具，用于下载Linux动态链接库的调试符号。支持通过debuginfod协议或直接URL下载调试符号，并支持递归下载依赖库的调试符号。

## 特性

- **debuginfod支持**: 从调试符号服务器查询和下载调试符号
- **URL下载**: 支持从预定义URL地址直接下载调试符号文件
- **递归依赖处理**: 自动分析依赖链，批量下载所有依赖库的调试符号
- **验证功能**: 验证下载的调试符号与二进制文件匹配
- **简单易用**: 直接通过`python3 download_debug_symbols.py`执行，无需复杂安装
- **彩色输出**: 提供清晰的进度反馈和错误报告

## 安装依赖

工具直接使用系统Python环境，无需创建虚拟环境。

```bash
# 安装必需依赖
pip install pyelftools requests tqdm colorama
```

或者使用requirements.txt:

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

```bash
# 递归下载二进制文件及其依赖库的调试符号（默认）
python3 download_debug_symbols.py /usr/bin/ls

# 只下载主二进制文件的调试符号，不下载依赖库
python3 download_debug_symbols.py /usr/bin/ls --no-recursive

# 递归下载，设置最大深度
python3 download_debug_symbols.py /usr/bin/ls --depth 5

# 从URL下载调试符号
python3 download_debug_symbols.py --url https://example.com/debug.so

# 指定输出目录
python3 download_debug_symbols.py /usr/bin/ls --output ./my_symbols
```

### 命令行选项

```
用法: python3 download_debug_symbols.py [-h] [--url URL] [--recursive] [--no-recursive] [--depth DEPTH]
                       [--output OUTPUT] [--no-verify] [--config CONFIG]
                       [--debuginfod-server DEBUGINFOD_SERVER] [--verbose]
                       [--quiet]
                       [binary]

下载Linux动态链接库的调试符号

位置参数:
  binary                 要下载调试符号的二进制文件路径

选项:
  -h, --help            显示帮助信息
  --url URL             调试符号文件的直接URL地址
  --recursive, -r       递归下载所有依赖库的调试符号（默认启用）
  --no-recursive        禁用递归下载，只下载主二进制文件的调试符号
  --depth DEPTH, -d DEPTH
                        递归下载的最大深度（默认：3）
  --output OUTPUT, -o OUTPUT
                        调试符号输出目录（默认：./debug_symbols）
  --no-verify           不验证下载的调试符号
  --config CONFIG       配置文件路径（默认：config/default_config.json）
  --debuginfod-server DEBUGINFOD_SERVER
                        debuginfod服务器URL（可多次指定）
  --verbose, -v         显示详细输出
  --quiet, -q           静默模式，只显示错误
```

### 配置文件

工具使用JSON格式的配置文件，默认位置为`config/default_config.json`:

```json
{
  "debuginfod_servers": [
    "https://debuginfod.debian.net/",
    "https://debuginfod.archlinux.org/",
    "https://debuginfod.elfutils.org/"
  ],
  "max_retries": 3,
  "timeout": 30,
  "output_dir": "./debug_symbols",
  "recursive_depth": 3,
  "verify_symbols": true,
  "parallel_downloads": 1
}
```

### Ubuntu 24.04 用户

Ubuntu 24.04 用户可以优先使用 Debian debuginfod 服务器，因为 Ubuntu 基于 Debian 且软件包兼容性较高。工具已提供 Ubuntu 专用配置文件：

```bash
# 使用 Ubuntu 专用配置
python3 download_debug_symbols.py /usr/bin/ls --config config/ubuntu_24.04_config.json
```

Ubuntu 专用配置 (`config/ubuntu_24.04_config.json`) 已经过优化，包含可用的调试符号服务器。如果仍无法找到调试符号，可能是因为：

1. 特定软件包的调试符号未上传到公共服务器
2. 需要使用 Ubuntu 官方的 ddebs 仓库手动下载
3. 构建ID在服务器上不存在

对于 Ubuntu 特定软件包，可以尝试手动从 Ubuntu ddebs 仓库下载调试符号包 (.ddeb)。

## 项目结构

```
.
├── download_debug_symbols.py      # 主脚本
├── requirements.txt               # 依赖说明
├── README.md                      # 本文档
├── config/
│   ├── default_config.json       # 默认配置文件
│   └── ubuntu_24.04_config.json  # Ubuntu 24.04专用配置
├── src/
│   ├── core/                     # 核心功能模块
│   │   ├── __init__.py
│   │   ├── dependency_checker.py # 依赖检查
│   │   ├── elf_analyzer.py       # ELF文件分析
│   │   ├── debuginfod_client.py  # debuginfod客户端
│   │   └── downloader.py         # 下载器
│   └── ui/                       # 用户界面模块
│       ├── __init__.py
│       └── output_handler.py     # 输出处理器
└── tests/                        # 测试目录
```

## 工作原理

1. **ELF文件分析**: 使用`pyelftools`库解析二进制文件，提取构建ID（Build ID）和依赖库信息
2. **debuginfod查询**: 通过构建ID向debuginfod服务器查询对应的调试符号
3. **下载调试符号**: 从找到的URL下载调试符号文件
4. **递归处理**: 分析所有依赖库，重复上述过程
5. **验证**: 验证下载的文件完整性和匹配性

## 调试符号来源

工具支持以下调试符号来源：

1. **debuginfod服务器**: 标准的调试符号分发协议，支持多个备用服务器
2. **直接URL**: 从指定的HTTP/HTTPS URL下载调试符号文件

## 常见问题

### 1. 缺少构建ID

某些二进制文件可能没有构建ID。这种情况下工具会显示错误信息并跳过该文件。

### 2. debuginfod服务器不可用

工具支持多个备用服务器，如果默认服务器不可用，会自动尝试其他服务器。也可以通过`--debuginfod-server`参数指定自定义服务器。

### 3. 权限问题

下载的调试符号默认保存到当前目录下的`debug_symbols`文件夹。确保有写入权限，或使用`--output`参数指定其他目录。

### 4. 网络连接问题

工具实现了重试机制，在网络不稳定时自动重试。可以通过配置文件调整重试次数和超时时间。

## 开发

### 运行测试

```bash
# 运行单元测试
python3 -m pytest tests/

# 运行集成测试
python3 tests/integration_test.py
```

### 添加新功能

1. 在`src/core/`目录下添加新的模块
2. 在主脚本`download_debug_symbols.py`中集成新功能
3. 添加相应的测试用例

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request来改进这个工具。