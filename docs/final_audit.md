# 最终审计报告

作者：王宇晨

## 运行结果

已完成并通过：

- `python main.py self-check`
- `python main.py keygen --out results/demo_user --password 123456 --kem ML-KEM-768`
- `python main.py encrypt --mode hybrid --pub results/demo_user_public.json --in examples/sample_text.txt --out results/sample_text.enc`
- `python main.py decrypt --priv results/demo_user_private.json --password 123456 --in results/sample_text.enc --out results/sample_text.dec.txt`
- `python main.py attack-test`
- `python main.py benchmark`
- `pytest -q`

## 摘要

- Python：3.12.10
- ML-KEM provider：`pqcrypto educational fallback provider`
- fallback 原因：当前 Windows 原生环境未发现本地 `liboqs` 动态库。
- self-check：PASS
- 真实加解密：PASS
- 攻击测试：4/4 PASS
- benchmark：180 行结果
- pytest：11 passed

## 关键产物

- UI 入口：`run_app.py`
- CLI 入口：`main.py`
- benchmark CSV：`results/benchmark_results.csv`
- 攻击测试 CSV：`results/attack_test_results.csv`
- 图表：`results/figures/encryption_time_by_mode.png`
- 图表：`results/figures/total_time_by_file_size.png`
- 课程报告：`docs/course_report.md`
- 安全分析：`docs/security_analysis.md`
