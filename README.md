# 后量子混合文件加密系统

课程设计题目：《面向后量子安全的混合文件加密系统设计与实现：基于 ML-KEM、X25519 与 AES-GCM》

作者：王宇晨

> GitHub 使用建议：先阅读 [INSTALL.md](INSTALL.md) 完成环境安装；上传步骤见 [GITHUB_UPLOAD.md](GITHUB_UPLOAD.md)。

本项目是一个可运行、可演示、可测试的课程设计原型系统，提供 PySide6 桌面 UI、CLI、pytest 测试、攻击测试、性能测试、实验结果 CSV、图表与课程报告草稿。系统用于课程设计与原型验证，不宣称达到生产级商用安全。

## 功能概览

- Classic 模式：X25519 + HKDF-SHA256 + AES-256-GCM
- PQC 模式：ML-KEM + HKDF-SHA256 + AES-256-GCM
- Hybrid 模式：X25519 + ML-KEM + HKDF-SHA256 + AES-256-GCM
- 私钥包使用口令 + scrypt + AES-GCM 加密保存
- envelope 文件格式包含 magic、版本化 JSON header 和认证密文
- UI 支持密钥管理、文件加解密、攻击测试、benchmark、证据展示和日志导出
- CLI 和 UI 复用 service 层

## 当前 ML-KEM Provider

代码优先尝试 `liboqs-python`。当前 Windows 环境中 Python 包安装成功，但 `liboqs` 动态库自动构建需要本机 CMake/C/C++ 构建环境；若导入失败，系统会切换到明确标注的 `pqcrypto educational fallback provider`。该 fallback 仅用于课程演示与实验复现，不用于真实生产部署。

Windows 原生使用 `liboqs-python` 的建议：

1. 安装 Visual Studio Build Tools，勾选 C++ 桌面开发工具链。
2. 安装 CMake 与 Ninja。
3. 重新运行 `pip install liboqs-python` 并导入 `oqs` 触发本地 liboqs 构建。

也可使用 WSL2 或 Docker 构建 liboqs 后运行本项目。

## 快速开始

```powershell
cd D:\secret\pqc_hybrid_encryptor
.\scripts\setup_windows.ps1
.\.venv\Scripts\python.exe run_app.py
```

Linux/WSL：

```bash
cd /path/to/pqc_hybrid_encryptor
bash scripts/setup_linux.sh
./.venv/bin/python run_app.py
```

CLI 示例：

```powershell
.\.venv\Scripts\python.exe main.py self-check
.\.venv\Scripts\python.exe main.py keygen --out results/demo_user --password 123456 --kem ML-KEM-768
.\.venv\Scripts\python.exe main.py encrypt --mode hybrid --pub results/demo_user_public.json --in examples/sample_text.txt --out results/sample_text.enc
.\.venv\Scripts\python.exe main.py decrypt --priv results/demo_user_private.json --password 123456 --in results/sample_text.enc --out results/sample_text.dec.txt
.\.venv\Scripts\python.exe main.py attack-test
.\.venv\Scripts\python.exe main.py benchmark
.\.venv\Scripts\python.exe -m pytest -q
```

## UI 使用说明

启动后左侧导航包含：

- 系统概览：查看三种模式和依赖状态
- 密钥管理：生成、导入、检查公钥包和口令保护私钥包
- 文件加密：选择文件、公钥、模式和参数集后生成 envelope 密文
- 文件解密：选择密文、私钥包和口令后恢复明文
- 攻击测试：一键运行篡改、错误私钥、错误口令、随机性测试
- 性能测试：运行完整 benchmark 并导出 CSV 与图表
- 密码证据：展示最近一次 envelope 摘要，适合答辩截图
- 运行日志：查看和导出运行日志

日志不会记录私钥明文、共享秘密、AES 密钥或口令。

## 测试与实验

```powershell
.\scripts\run_tests.ps1
.\scripts\run_benchmark.ps1
.\.venv\Scripts\python.exe main.py attack-test
```

默认 benchmark 覆盖 1KB、100KB、1MB、10MB，Classic/PQC/Hybrid，ML-KEM-512/768/1024，每组重复 5 次。结果位于：

- `results/benchmark_results.csv`
- `results/attack_test_results.csv`
- `results/figures/encryption_time_by_mode.png`
- `results/figures/total_time_by_file_size.png`

## 文件格式摘要

加密文件格式：

```text
Magic bytes: PQHFE1
Header length: 4 bytes big-endian
Header JSON: UTF-8 canonical JSON
Ciphertext: AES-GCM ciphertext || tag
```

Header 记录版本、模式、KEM 参数集、salt、nonce、X25519 ephemeral public key、ML-KEM ciphertext、原文件名、原文件大小、原文 SHA-256、创建时间和 `aad_hash`。Header 不保存 AES key、shared secret、私钥或口令。

私钥文件使用：

```text
password -> scrypt -> AES-GCM key -> encrypted private key JSON
```

公钥文件明文保存并包含 SHA-256 指纹。

## 项目结构

核心目录：

- `app/crypto`：AES-GCM、HKDF、X25519、ML-KEM provider、混合 KEM、密钥包、文件格式
- `app/services`：加密、解密、攻击测试、性能测试、报告导出
- `app/ui`：PySide6 桌面 UI 全部页面
- `tests`：pytest 自动化测试
- `docs`：课程报告、设计说明、用户手册、安全分析和答辩提纲
- `results`：实验 CSV、图表、日志和演示输出
- `scripts`：安装、测试、benchmark 和 Windows 打包脚本

## 打包

```powershell
.\scripts\package_windows.ps1
```

打包产物输出到 `build_outputs/`。详见 `docs/user_manual.md`。

## 已知限制

- 本系统是课程设计和原型验证，不宣称达到生产级安全。
- 系统依赖第三方密码库，安全性依赖库实现质量。
- 当前环境中 `liboqs-python` 包可安装，但缺少本地 `liboqs` 动态库时会使用 `pqcrypto educational fallback provider`。
- 本系统不实现身份认证、证书链验证和多用户信任管理。
- 本系统不解决终端主机被入侵时的安全问题。
- 私钥口令强度由用户决定，弱口令会降低安全性。
- benchmark 结果只代表当前机器环境。
