# GitHub 上传步骤

## 1. 初始化仓库

```powershell
cd D:\secret\pqc_hybrid_encryptor_github
git init
git add .
git commit -m "Initial commit: PQC hybrid file encryptor course project"
```

## 2. 关联远程仓库

先在 GitHub 上新建一个空仓库，例如：

```text
pqc-hybrid-file-encryptor
```

然后执行：

```powershell
git branch -M main
git remote add origin https://github.com/<your-username>/pqc-hybrid-file-encryptor.git
git push -u origin main
```

## 3. 上传前检查

```powershell
git status
git ls-files | Select-String ".venv|private|.enc|app.log"
```

如果输出包含私钥、密文、日志或虚拟环境文件，请不要上传，先删除或确认 `.gitignore` 生效。

