# 安装与运行说明

作者：王宇晨

本项目是数字密码技术课程设计项目，题目为《面向后量子安全的混合文件加密系统设计与实现：基于 ML-KEM、X25519 与 AES-GCM》。

## 1. 环境要求

- Python 3.11 或 3.12
- Windows 10/11、Linux 或 WSL2
- 推荐使用独立虚拟环境

主要依赖：

- PySide6：桌面 UI
- cryptography：AES-GCM、HKDF、X25519、scrypt
- pqcrypto / liboqs-python：ML-KEM provider
- pytest：自动化测试
- pandas、matplotlib：benchmark 和图表
- PyInstaller：Windows 打包

## 2. Windows 一键安装

在 PowerShell 中执行：

```powershell
cd pqc_hybrid_encryptor_github
.\scripts\setup_windows.ps1
```

启动 UI：

```powershell
.\.venv\Scripts\python.exe run_app.py
```

## 3. Linux / WSL 安装

```bash
cd pqc_hybrid_encryptor_github
bash scripts/setup_linux.sh
./.venv/bin/python run_app.py
```

## 4. CLI 使用

```powershell
.\.venv\Scripts\python.exe main.py self-check
.\.venv\Scripts\python.exe main.py keygen --out results/demo_user --password 123456 --kem ML-KEM-768
.\.venv\Scripts\python.exe main.py encrypt --mode hybrid --pub results/demo_user_public.json --in examples/sample_text.txt --out results/sample_text.enc
.\.venv\Scripts\python.exe main.py decrypt --priv results/demo_user_private.json --password 123456 --in results/sample_text.enc --out results/sample_text.dec.txt
.\.venv\Scripts\python.exe main.py attack-test
.\.venv\Scripts\python.exe main.py benchmark
```

## 5. 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

或：

```powershell
.\scripts\run_tests.ps1
```

## 6. Benchmark

```powershell
.\scripts\run_benchmark.ps1
```

输出：

- `results/benchmark_results.csv`
- `results/figures/encryption_time_by_mode.png`
- `results/figures/total_time_by_file_size.png`

## 7. Windows 打包

```powershell
.\scripts\package_windows.ps1
```

产物输出到：

```text
build_outputs/dist/PQC-Hybrid-Encryptor
```

## 8. ML-KEM Provider 说明

系统优先使用 `liboqs-python`。如果当前系统没有安装本地 `liboqs` 动态库，程序会使用 `pqcrypto` 中的 ML-KEM provider 完成课程实验。

如需使用 liboqs-python provider，请安装：

- Visual Studio Build Tools（Windows，含 C++ 桌面开发工具链）
- CMake
- Ninja
- liboqs 动态库

并确保 `oqs.dll` 或 `liboqs.dll` 位于 `%USERPROFILE%\_oqs\bin` 或 `OQS_INSTALL_PATH\bin`。

## 9. 注意事项

- 不要提交 `.venv/`。
- 不要提交生成的私钥包。
- 不要提交真实待加密文件或解密后的敏感文件。
- 本系统用于课程设计和原型验证，不宣称达到生产级商用安全。

