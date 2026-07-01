# 用户手册

## 安装

Windows：

```powershell
cd D:\secret\pqc_hybrid_encryptor
.\scripts\setup_windows.ps1
```

Linux/WSL：

```bash
bash scripts/setup_linux.sh
```

## 启动 UI

```powershell
.\.venv\Scripts\python.exe run_app.py
```

## CLI

```powershell
.\.venv\Scripts\python.exe main.py self-check
.\.venv\Scripts\python.exe main.py keygen --out results/demo_user --password 123456 --kem ML-KEM-768
.\.venv\Scripts\python.exe main.py encrypt --mode hybrid --pub results/demo_user_public.json --in examples/sample_text.txt --out results/sample_text.enc
.\.venv\Scripts\python.exe main.py decrypt --priv results/demo_user_private.json --password 123456 --in results/sample_text.enc --out results/sample_text.dec.txt
.\.venv\Scripts\python.exe main.py attack-test
.\.venv\Scripts\python.exe main.py benchmark
```

## UI 操作流程

1. 打开“密钥管理”，选择 ML-KEM 参数集，设置输出前缀和私钥口令，生成密钥。
2. 打开“文件加密”，选择待加密文件和接收方公钥包，选择模式和参数集，点击加密。
3. 打开“文件解密”，选择密文文件和私钥包，输入私钥口令，点击解密。
4. 打开“密码证据”，查看 envelope、算法、字段长度和 hash 对比。
5. 打开“攻击测试”或“性能测试”，生成实验结果。

## 打包

```powershell
.\scripts\package_windows.ps1
```

输出目录为 `build_outputs/dist/PQC-Hybrid-Encryptor`。

## liboqs Windows 原生方案

若希望使用 liboqs-python provider，请安装 Visual Studio Build Tools、CMake 和 Ninja，并保证 `oqs.dll` 或 `liboqs.dll` 位于 `%USERPROFILE%\_oqs\bin` 或 `OQS_INSTALL_PATH\bin`。若未安装，系统会使用 pqcrypto educational fallback provider。
