# 阶段审查记录

## Stage 0：环境与项目初始化

Project Manager：已创建独立目录 `pqc_hybrid_encryptor` 和独立 `.venv`，未污染上级目录。依赖文件、README 初稿、样例文件和基础目录已建立。

Crypto Engineer：确认 `cryptography` 可安装；`liboqs-python` Python 包可安装，但当前 Windows 原生环境缺少本地 liboqs 动态库。已尝试补充 CMake/Ninja，仍无法直接完成 liboqs 动态库安装，因此采用 provider 抽象并保留 pqcrypto educational fallback。

Security Reviewer：README 和安全文档必须明确 fallback 仅用于课程演示，不用于生产安全。已落实。

## Stage 1：密码核心模块

Crypto Engineer：AES-GCM 使用 32 字节 key 和 12 字节随机 nonce；HKDF 使用 SHA-256、32 字节 salt，并将系统名、版本、模式和 KEM 参数集绑定到 info。X25519 使用 `cryptography` 原语；ML-KEM 使用 provider 接口，不自制算法。

Test Engineer：核心测试覆盖 HKDF 确定性、三种模式正确性、二进制文件、随机性和文件格式错误。

Security Reviewer：私钥包使用 scrypt + AES-GCM 保护，日志未输出私钥、共享秘密、AES key 或口令。

## Stage 2：加密解密服务层

Crypto Engineer：Classic、PQC、Hybrid 三种 KDF 输入分别为 X25519、ML-KEM、X25519 || ML-KEM。Envelope header 作为 AES-GCM AAD 绑定。

Project Manager：CLI 和 UI 均复用 service 层，避免重复实现。

Test Engineer：真实文件加密解密已通过 pytest。

## Stage 3：CLI

Test Engineer：`self-check`、`keygen`、`encrypt`、`decrypt` 已通过 CLI smoke test。

Project Manager：CLI 参数覆盖课程要求的入口命令。

## Stage 4：UI

UI Engineer：实现左侧导航、右侧功能区、底部状态栏和进度条。八个页面均存在，按钮连接真实 service。已通过 Qt offscreen 主窗口实例化检查。

Security Reviewer：UI 错误提示面向普通用户，不展示 Python traceback；日志只记录操作状态和异常类型。

## Stage 5：实验与可视化

Benchmark Engineer：benchmark 覆盖 1KB、100KB、1MB、10MB，三种模式和三种 ML-KEM 参数集，默认每组重复 5 次。已验证 CSV 与两张图可生成。

Course Report Writer：报告中已写入实验结果解释，强调 benchmark 只代表当前机器环境。

## Stage 6：攻击测试

Test Engineer：攻击测试覆盖密文篡改、错误私钥、错误口令和同文件多次加密随机性。CLI 已运行并生成 `results/attack_test_results.csv`。

Crypto Engineer：篡改和错误密钥均由 AES-GCM 认证失败检测，不输出错误明文。

## Stage 7：文档

Course Report Writer：`course_report.md` 包含 16 个指定章节，创新点和安全限制逐条写明。

Security Reviewer：`security_analysis.md` 明确威胁模型、系统边界、第三方库依赖和 fallback 限制。

Project Manager：README、设计说明、用户手册、安全分析和答辩提纲均已生成。

## Stage 8：最终审计

Final Auditor：已实际运行以下命令：

- `python main.py self-check`
- `python main.py keygen --out results/demo_user --password 123456 --kem ML-KEM-768`
- `python main.py encrypt --mode hybrid --pub results/demo_user_public.json --in examples/sample_text.txt --out results/sample_text.enc`
- `python main.py decrypt --priv results/demo_user_private.json --password 123456 --in results/sample_text.enc --out results/sample_text.dec.txt`
- `python main.py attack-test`
- `python main.py benchmark`
- `pytest -q`

审计结果：

- `self-check`：PASS，当前 provider 为 `pqcrypto educational fallback provider`。
- 真实 Hybrid 加密/解密：PASS，`sample_text.txt` 与解密文件 SHA-256 一致。
- 攻击测试：4 项全部 PASS。
- benchmark：生成 180 行结果，CSV 与两张图已输出。
- pytest：11 passed。

最终结论：项目满足课程设计要求，可运行、可演示、可复现、可测试、可答辩。
