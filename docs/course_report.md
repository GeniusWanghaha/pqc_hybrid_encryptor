# 《面向后量子安全的混合文件加密系统设计与实现：基于 ML-KEM、X25519 与 AES-GCM》课程设计报告草稿

作者：王宇晨

## 1. 摘要

本课程设计实现了一个带桌面 UI、CLI、攻击测试、性能测试和实验结果导出的后量子混合文件加密系统。系统支持 Classic、PQC 和 Hybrid 三种模式：Classic 使用 X25519 密钥交换，PQC 使用 ML-KEM 密钥封装，Hybrid 同时组合 X25519 与 ML-KEM，再通过 HKDF-SHA256 派生 AES-256-GCM 会话密钥。系统设计了版本化 envelope 文件格式，将算法标识、salt、nonce、KEM 密文和原文件摘要写入 header，并将 header 作为 AES-GCM AAD 绑定，从而检测密文和元数据篡改。

本系统是课程设计和原型验证，不宣称达到生产级安全。当前实现优先使用 liboqs-python；在 Windows 原生环境缺少 liboqs 动态库时，提供明确标注为 educational fallback 的 pqcrypto ML-KEM provider，以保证课程演示和实验复现。

## 2. 选题背景与意义

量子计算的发展使传统公钥密码面临潜在风险。Shor 算法可在足够强的量子计算机上威胁 RSA、Diffie-Hellman 和椭圆曲线密码。文件加密系统通常依赖公钥机制分发会话密钥，因此需要探索向后量子密码迁移的工程方案。

NIST 后量子密码标准化推动了 ML-KEM 等算法的应用。实际系统迁移中，完全替换传统算法存在兼容性和实现成熟度问题，因此混合密钥协商是一种常见过渡思路。本课题通过实现 X25519 与 ML-KEM 的混合文件加密系统，展示传统密码与后量子密码组合的设计方法和工程验证流程。

## 3. 后量子密码简介

后量子密码是指在已知量子攻击模型下仍被认为安全的密码算法。ML-KEM 来源于 CRYSTALS-Kyber，是基于格问题的密钥封装机制。KEM 工作流程包括密钥生成、封装和解封装：接收方生成公私钥，发送方用公钥封装得到共享秘密和 KEM 密文，接收方用私钥解封装得到同一共享秘密。

本系统不自行实现 ML-KEM 内部算法，而调用第三方密码库。这样可避免自制密码算法带来的安全风险。

## 4. 需求分析

系统需求包括：

- 生成 X25519 与 ML-KEM 接收方密钥对。
- 公钥包可明文导出，私钥包必须口令加密保存。
- 支持 Classic、PQC、Hybrid 三种加密模式。
- 使用 AES-256-GCM 对文件内容进行认证加密。
- 解密时自动解析 envelope，校验 magic、版本、算法字段和必需字段。
- 支持篡改检测、错误私钥、错误口令和多次加密随机性测试。
- 提供 PySide6 桌面 UI、CLI、pytest、benchmark 和文档。

## 5. 系统总体设计

系统分为四层：

- `app.crypto`：密码原语封装，包括 AES-GCM、HKDF、X25519、ML-KEM provider、混合 KEM、密钥包和文件格式。
- `app.services`：业务服务层，包括加密、解密、攻击测试、性能测试和报告导出。CLI 和 UI 复用该层。
- `app.ui`：PySide6 桌面界面，包括系统概览、密钥管理、文件加密、文件解密、攻击测试、性能测试、密码证据和运行日志。
- `tests`：pytest 自动化测试，覆盖正确性、篡改检测、错误密钥、文件格式、HKDF 和 CLI smoke。

## 6. 密码方案设计

接收方长期持有 X25519 static key pair 与 ML-KEM key pair。

Classic 模式中，发送方生成 X25519 临时密钥，与接收方 X25519 公钥计算共享秘密。KDF 输入为 `shared_x25519`。

PQC 模式中，发送方使用接收方 ML-KEM 公钥封装，得到 `shared_mlkem` 和 `mlkem_ciphertext`。KDF 输入为 `shared_mlkem`。

Hybrid 模式中，发送方同时执行 X25519 与 ML-KEM，KDF 输入为 `shared_x25519 || shared_mlkem`。

所有模式均生成 32 字节随机 salt，使用 HKDF-SHA256 派生 32 字节 AES key。HKDF info 绑定系统名、版本、模式和 KEM 参数集。文件内容使用 AES-256-GCM 加密，nonce 为 12 字节随机值，envelope header 作为 AAD。

## 7. 文件格式设计

加密文件格式如下：

```text
Magic bytes: PQHFE1
Header length: 4 bytes big-endian
Header JSON: UTF-8
Ciphertext: bytes
```

Header 包含：

- `version`
- `mode`
- `kem_alg`
- `aead`
- `kdf`
- `salt_b64`
- `nonce_b64`
- `x25519_ephemeral_public_b64`
- `mlkem_ciphertext_b64`
- `original_filename`
- `original_size`
- `plaintext_sha256`
- `created_at`
- `aad_hash`

Header 不保存 AES key、shared secret、私钥或口令。`aad_hash` 用于辅助展示元数据摘要，AES-GCM AAD 用于实际认证绑定。

## 8. UI 功能设计

UI 使用 PySide6 实现，窗口标题为“后量子混合文件加密系统”。左侧为导航栏，右侧为功能区，底部为状态栏和进度条。

页面包括：

- 系统概览：展示系统名称、三种模式、安全说明和依赖检测状态。
- 密钥管理：生成、导入、导出密钥包，显示 SHA-256 指纹。
- 文件加密：选择文件、公钥、模式、参数集和输出路径。
- 文件解密：选择密文、私钥包、口令和输出路径。
- 攻击测试：运行四类攻击测试并导出 CSV。
- 性能测试：运行 benchmark、导出 CSV 和图表。
- 密码证据：展示 envelope 摘要和字段长度。
- 运行日志：显示并导出日志。

## 9. 系统实现

核心实现调用 `cryptography` 的 AESGCM、HKDF、X25519 和 scrypt。ML-KEM provider 优先使用 `liboqs-python`，若本机无 liboqs 动态库，则使用 `pqcrypto.kem.ml_kem_512/768/1024` 作为课程演示 fallback。

私钥包格式中，实际私钥 JSON 先序列化，再使用口令经 scrypt 派生的 AES-GCM 密钥加密。公钥包包含 X25519 公钥、ML-KEM 公钥和 SHA-256 指纹。

## 10. 测试方案

pytest 覆盖：

- 文本文件加密解密正确性。
- 二进制文件加密解密正确性。
- 密文最后一字节篡改必须失败。
- 使用另一套私钥解密必须失败。
- 使用错误私钥口令必须失败。
- 同一文件同一公钥多次加密密文不同且均可解密。
- magic 错误、header 缺字段、version 不支持必须失败。
- CLI keygen、encrypt、decrypt、self-check 可运行。

## 11. 实验结果与分析

系统 benchmark 生成 `results/benchmark_results.csv`，记录 keygen time、encapsulation time、HKDF time、AES encrypt/decrypt time、总加密/解密时间和密文大小。图表包括：

- `results/figures/encryption_time_by_mode.png`
- `results/figures/total_time_by_file_size.png`

实验结果通常显示文件较小时 KEM 与 Python 调度开销占比较高，文件变大后 AES-GCM 处理文件内容的时间占比增加。Hybrid 模式因为同时执行 X25519 和 ML-KEM，KEM 相关耗时通常高于单一模式。具体数值以当前机器运行结果为准。

## 12. 创新点总结

1. 引入 ML-KEM 后量子密钥封装机制，提高系统面对未来量子攻击时的安全性。
2. 采用 X25519 + ML-KEM 混合密钥协商结构，兼顾传统密码成熟性与后量子安全迁移需求。
3. 使用 HKDF 对多源共享秘密进行密钥派生，避免直接拼接密钥用于加密。
4. 使用 AES-GCM 实现认证加密，同时保证机密性和完整性。
5. 设计版本化 envelope 文件格式，支持密码敏捷性。
6. 设计完整 UI、攻击测试与性能测试模块，使系统具有可演示性和可验证性。

## 13. 安全性分析

安全目标包括文件内容机密性、密文完整性、元数据绑定和私钥静态保护。AES-GCM 提供认证加密，HKDF 将共享秘密派生为固定长度会话密钥，scrypt 增加离线猜测私钥口令的成本。

安全限制如下：

1. 本系统是课程设计和原型验证，不宣称达到生产级安全。
2. 系统依赖第三方密码库，安全性依赖库实现质量。
3. 本系统不实现身份认证和证书链验证。
4. 本系统不解决终端主机被入侵时的安全问题。
5. 私钥口令强度由用户决定，弱口令会降低安全性。
6. benchmark 结果只代表当前机器环境。

## 14. 不足与改进方向

后续可改进方向包括：加入证书或公钥认证机制、支持更完善的密钥生命周期管理、增加大文件流式加密、完善跨平台打包、接入稳定的 liboqs 二进制分发、加入多语言 UI 和更细粒度的审计日志。

## 15. 结论

本课程设计完成了后量子混合文件加密系统的完整工程实现。系统将 ML-KEM、X25519、HKDF 和 AES-GCM 组合到可运行的桌面应用与 CLI 中，并通过自动化测试、攻击测试和性能测试验证关键功能。该系统适合作为后量子密码迁移、混合密钥协商和认证加密文件格式的课程展示项目。

## 16. 参考文献

1. NIST, FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard.
2. RFC 7748: Elliptic Curves for Security.
3. RFC 5869: HMAC-based Extract-and-Expand Key Derivation Function.
4. NIST SP 800-38D: Recommendation for Galois/Counter Mode.
5. Python cryptography project documentation.
6. Open Quantum Safe liboqs and liboqs-python documentation.
