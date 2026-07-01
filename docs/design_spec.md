# 设计说明

## 架构

系统采用 crypto/service/UI/CLI 分层。密码核心模块只暴露清晰的输入输出，不处理 UI；service 层组合密码流程并返回结构化结果；UI 和 CLI 复用 service 层，避免两套逻辑分叉。

## 密钥

公钥包：

```json
{
  "type": "pqc_hybrid_public_key",
  "version": "1.0",
  "kem_alg": "ML-KEM-768",
  "x25519_public_b64": "...",
  "mlkem_public_b64": "...",
  "fingerprint": "..."
}
```

私钥包外层：

```json
{
  "type": "pqc_hybrid_private_key",
  "version": "1.0",
  "kdf": "scrypt",
  "salt_b64": "...",
  "nonce_b64": "...",
  "ciphertext_b64": "...",
  "public_fingerprint": "..."
}
```

## Envelope

文件格式为 `PQHFE1 || header_len || header_json || ciphertext`。解密时严格校验 magic、version、mode、aead、kdf、kem_alg 和必要字段。

## AAD

AES-GCM AAD 使用 canonical JSON header。任何 header 字段变化都会导致认证失败或格式校验失败。

## Provider

`app.crypto.mlkem_provider` 定义统一 provider 接口。优先使用 liboqs-python；若未发现本地 liboqs 动态库，则使用 pqcrypto fallback，并在 UI 与文档中标识为 educational fallback。
