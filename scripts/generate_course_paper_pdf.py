from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.crypto.file_format import read_envelope


OUTPUT_DIR = PROJECT_ROOT / "output" / "pdf"
ASSET_DIR = OUTPUT_DIR / "assets"
PDF_PATH = OUTPUT_DIR / "王宇晨_后量子混合文件加密系统课程论文.pdf"


def register_fonts() -> tuple[str, str]:
    regular_candidates = [
        r"C:\Windows\Fonts\NotoSerifSC-VF.ttf",
        r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simsun.ttc",
    ]
    bold_candidates = [
        r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]
    regular = next(Path(p) for p in regular_candidates if Path(p).exists())
    bold = next(Path(p) for p in bold_candidates if Path(p).exists())
    pdfmetrics.registerFont(TTFont("PaperCN", str(regular)))
    pdfmetrics.registerFont(TTFont("PaperCN-Bold", str(bold)))
    return "PaperCN", "PaperCN-Bold"


FONT, BOLD_FONT = register_fonts()


def clean_text(text: str) -> str:
    text = text.replace("AES-256-GCM", "AES-GCM")
    text = text.replace("HKDF-SHA256", "HKDF")
    text = text.replace("ML-KEM", "MLKEM")
    text = text.replace("X25519", "X25519")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def make_styles():
    base = getSampleStyleSheet()
    base.add(
        ParagraphStyle(
            name="TitleCN",
            fontName=BOLD_FONT,
            fontSize=22,
            leading=32,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#243447"),
            spaceAfter=18,
        )
    )
    base.add(
        ParagraphStyle(
            name="SubtitleCN",
            fontName=FONT,
            fontSize=13,
            leading=22,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#4F5B66"),
            spaceAfter=8,
        )
    )
    base.add(
        ParagraphStyle(
            name="H1CN",
            fontName=BOLD_FONT,
            fontSize=15,
            leading=23,
            textColor=colors.HexColor("#243447"),
            spaceBefore=14,
            spaceAfter=8,
        )
    )
    base.add(
        ParagraphStyle(
            name="H2CN",
            fontName=BOLD_FONT,
            fontSize=12,
            leading=19,
            textColor=colors.HexColor("#52657A"),
            spaceBefore=8,
            spaceAfter=4,
        )
    )
    base.add(
        ParagraphStyle(
            name="BodyCN",
            fontName=FONT,
            fontSize=10.5,
            leading=19,
            firstLineIndent=21,
            alignment=TA_LEFT,
            spaceAfter=4,
        )
    )
    base.add(
        ParagraphStyle(
            name="BodyNoIndentCN",
            fontName=FONT,
            fontSize=10.5,
            leading=18,
            alignment=TA_LEFT,
            spaceAfter=4,
        )
    )
    base.add(
        ParagraphStyle(
            name="CaptionCN",
            fontName=FONT,
            fontSize=9,
            leading=14,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#6B7280"),
            spaceBefore=3,
            spaceAfter=8,
        )
    )
    base.add(
        ParagraphStyle(
            name="CodeCN",
            fontName=FONT,
            fontSize=9,
            leading=14,
            leftIndent=10,
            rightIndent=10,
            backColor=colors.HexColor("#F4F6F8"),
            borderColor=colors.HexColor("#D0D7DE"),
            borderWidth=0.4,
            borderPadding=6,
            spaceBefore=5,
            spaceAfter=8,
        )
    )
    return base


S = make_styles()


def p(text: str):
    return Paragraph(clean_text(text), S["BodyCN"])


def pn(text: str):
    return Paragraph(clean_text(text), S["BodyNoIndentCN"])


def h1(text: str):
    return Paragraph(text, S["H1CN"])


def h2(text: str):
    return Paragraph(text, S["H2CN"])


def cap(text: str):
    return Paragraph(text, S["CaptionCN"])


def bullets(items: list[str]):
    return ListFlowable(
        [ListItem(Paragraph(clean_text(item), S["BodyNoIndentCN"]), leftIndent=8) for item in items],
        bulletType="bullet",
        leftIndent=18,
        bulletFontName=FONT,
    )


def nums(items: list[str]):
    return ListFlowable(
        [ListItem(Paragraph(clean_text(item), S["BodyNoIndentCN"]), leftIndent=8) for item in items],
        bulletType="1",
        leftIndent=22,
        bulletFontName=FONT,
    )


def table(data: list[list[str]], widths: list[float]):
    head = ParagraphStyle("TblHead", fontName=BOLD_FONT, fontSize=9, leading=13, textColor=colors.HexColor("#243447"))
    body = ParagraphStyle("TblBody", fontName=FONT, fontSize=9, leading=13, textColor=colors.HexColor("#2E3440"))
    wrapped = []
    for i, row in enumerate(data):
        wrapped.append([Paragraph(clean_text(str(cell)), head if i == 0 else body) for cell in row])
    t = Table(wrapped, colWidths=widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEAF3")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FB")]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B8C2CC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def image(path: Path, title: str, max_width: float = 15.6 * cm, max_height: float = 8.5 * cm):
    im = Image(str(path))
    scale = min(max_width / im.imageWidth, max_height / im.imageHeight)
    im.drawWidth = im.imageWidth * scale
    im.drawHeight = im.imageHeight * scale
    return KeepTogether([im, cap(title)])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 8)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawString(1.8 * cm, 1.05 * cm, "面向后量子安全的混合文件加密系统课程论文")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.05 * cm, f"第 {doc.page} 页")
    canvas.restoreState()


def read_attack_rows() -> list[list[str]]:
    path = PROJECT_ROOT / "results" / "attack_test_results.csv"
    rows = [["测试项目", "结果", "说明"]]
    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                rows.append([row["test_name"], "通过" if row["passed"] == "True" else "失败", row["detail"]])
    return rows


def bench_summary() -> list[list[str]]:
    path = PROJECT_ROOT / "results" / "benchmark_results.csv"
    with path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    avg_enc = sum(float(r["total_encrypt_time"]) for r in rows) / len(rows)
    avg_dec = sum(float(r["total_decrypt_time"]) for r in rows) / len(rows)
    sizes = sorted({int(r["file_size"]) for r in rows})
    return [
        ["指标", "结果"],
        ["数据行数", str(len(rows))],
        ["测试模式", "Classic、PQC、Hybrid"],
        ["参数集", "MLKEM512、MLKEM768、MLKEM1024"],
        ["文件大小", "、".join(f"{s} bytes" for s in sizes)],
        ["平均加密耗时", f"{avg_enc:.6f} 秒"],
        ["平均解密耗时", f"{avg_dec:.6f} 秒"],
    ]


def story():
    enc_path = PROJECT_ROOT / "results" / "sample_text.enc"
    header = {}
    ct_len = 0
    if enc_path.exists():
        header, ct = read_envelope(enc_path)
        ct_len = len(ct)

    st = []
    st.append(Spacer(1, 2.4 * cm))
    st.append(Paragraph("面向后量子安全的混合文件加密系统设计与实现", S["TitleCN"]))
    st.append(Paragraph("基于 MLKEM、X25519 与 AES-GCM", S["TitleCN"]))
    st.append(Spacer(1, 1.0 * cm))
    st.append(Paragraph("课程论文", S["SubtitleCN"]))
    st.append(Paragraph("作者：王宇晨", S["SubtitleCN"]))
    st.append(Paragraph("数字密码技术课程设计", S["SubtitleCN"]))
    st.append(Paragraph("2026 年 7 月", S["SubtitleCN"]))
    st.append(PageBreak())

    st.append(h1("摘要"))
    st.append(p("随着量子计算技术的发展，传统公钥密码体制面临潜在的长期安全风险。文件加密系统在保护本地数据、课程资料和实验数据时，通常需要使用公钥机制完成会话密钥分发，因此有必要研究面向后量子安全的混合密钥协商方案。本文设计并实现了一个完整的后量子混合文件加密系统，系统以 MLKEM、X25519、HKDF 和 AES-GCM 为核心，支持 Classic、PQC 和 Hybrid 三种加密模式，并提供桌面图形界面、命令行接口、密钥管理、攻击测试、性能测试、实验结果导出和证据展示页面。"))
    st.append(p("系统调用成熟密码库提供的标准接口，不自行实现底层密码算法。文件内容采用随机 nonce 的 AES-GCM 认证加密，并将版本化 envelope header 作为附加认证数据绑定，从而在密文或元数据被篡改时可靠失败。接收方私钥采用口令派生密钥后再用 AES-GCM 加密保存，避免私钥明文落盘。实验表明，系统能够完成文本与二进制文件的正确加解密，能够检测密文篡改、错误私钥和错误口令，并能够生成可复现的 benchmark CSV 和图表。"))
    st.append(pn("关键词：后量子密码；MLKEM；X25519；AES-GCM；HKDF；文件加密；PySide6"))

    st.append(h1("1 选题背景与意义"))
    st.append(p("RSA、Diffie-Hellman 和椭圆曲线密码是当前网络安全和数据保护系统中的重要基础。理论上，足够规模的通用量子计算机可利用 Shor 算法高效求解大整数分解和离散对数问题，从而威胁这些传统公钥密码算法。虽然大规模容错量子计算机尚未普及，但长期保密数据可能面临“现在窃取、将来解密”的风险。因此，面向后量子安全的密码迁移成为密码工程中的重要方向。"))
    st.append(p("NIST 后量子密码标准化工作推动了 MLKEM 等算法进入工程实践。与一次性替换所有传统算法相比，混合密钥协商方案将传统椭圆曲线密钥交换和后量子密钥封装机制组合使用，既保留传统算法成熟实现的优势，又为未来量子攻击模型下的安全迁移提供实验基础。本文所实现的系统正是围绕这一迁移思路展开，目标是在课程设计场景中构建一个功能完整、流程可演示、实验可复现的原型系统。"))

    st.append(h1("2 需求分析"))
    st.append(h2("2.1 功能需求"))
    st.append(bullets([
        "密钥管理：生成接收方 X25519 与 MLKEM 密钥对，支持三种 MLKEM 参数集。",
        "密钥导入导出：公钥包可明文保存并带 SHA-256 指纹，私钥包必须用口令加密保存。",
        "文件加密：支持 Classic、PQC、Hybrid 三种模式，并输出文件哈希、密文哈希、耗时和 envelope 摘要。",
        "文件解密：自动解析 envelope 中的模式和算法，认证失败时明确提示，不输出错误明文。",
        "攻击测试：支持密文篡改、错误私钥、错误口令和同一文件多次加密随机性测试。",
        "性能测试：记录密钥生成、封装、派生、加解密、总耗时和密文大小，并导出 CSV 与图表。",
        "图形界面：提供左侧导航、状态栏、日志区和适合课程答辩截图的密码证据页面。",
    ]))
    st.append(h2("2.2 非功能需求"))
    st.append(bullets([
        "算法实现调用可靠密码库，不自行发明或手写底层密码算法。",
        "CLI 与 UI 复用同一套服务层，避免逻辑分叉导致测试不一致。",
        "系统提供自动化测试和一键运行脚本，便于复现实验。",
        "日志不得记录私钥明文、共享秘密、AES 密钥或用户口令。",
        "系统定位为课程设计与原型验证系统，论文中不进行生产级安全宣称。",
    ]))

    st.append(h1("3 后量子密码与相关技术"))
    st.append(h2("3.1 MLKEM 密钥封装机制"))
    st.append(p("MLKEM 是基于格问题的密钥封装机制，适用于在公钥密码场景中协商共享秘密。KEM 通常包括密钥生成、封装和解封装三个步骤：接收方生成公私钥对，发送方使用接收方公钥封装得到共享秘密和密文，接收方使用私钥对 KEM 密文解封装得到同一共享秘密。本文将 MLKEM 作为后量子密钥建立组件。"))
    st.append(h2("3.2 X25519 密钥交换"))
    st.append(p("X25519 是现代椭圆曲线 Diffie-Hellman 密钥交换算法，具有实现成熟、性能较好和接口简洁等特点。在 Classic 模式中，系统使用发送方临时 X25519 私钥和接收方静态 X25519 公钥计算共享秘密；在 Hybrid 模式中，该共享秘密与 MLKEM 共享秘密共同作为 HKDF 输入。"))
    st.append(h2("3.3 HKDF 与 AES-GCM"))
    st.append(p("HKDF 用于从一个或多个共享秘密中派生固定长度的对称加密密钥。系统为每次加密生成 32 字节随机 salt，并将系统名、版本号、模式和参数集写入 info 字段，使派生密钥与上下文绑定。AES-GCM 是认证加密算法，可同时提供机密性与完整性。系统使用 12 字节随机 nonce，并将 envelope header 作为 AAD 进行认证绑定。"))

    st.append(h1("4 系统总体设计"))
    st.append(p("系统采用分层设计。密码核心层负责标准密码原语、混合密钥建立和密钥包保护；服务层负责组合加密、解密、攻击测试和性能测试流程；界面层使用 PySide6 实现用户交互；命令行入口用于自动化实验；测试目录提供 pytest 测试用例。"))
    st.append(table([
        ["层次", "职责"],
        ["密码核心层", "封装 AES-GCM、HKDF、X25519、MLKEM provider 和混合密钥建立流程。"],
        ["密钥与格式层", "负责公钥包、口令保护私钥包、envelope 文件格式、哈希计算和异常定义。"],
        ["服务层", "向 CLI 和 UI 提供统一业务能力，包括加密、解密、攻击测试和性能测试。"],
        ["界面与入口", "提供桌面 UI、命令行入口和用户交互。"],
        ["测试与实验", "提供自动化测试、实验数据、图表和课程文档。"],
    ], [4.0 * cm, 11.2 * cm]))
    st.append(cap("表 1 系统分层结构"))
    st.append(image(ASSET_DIR / "ui_01_系统概览.png", "图 1 系统概览页面", max_height=7.2 * cm))

    st.append(h1("5 密码方案设计"))
    st.append(table([
        ["模式", "密钥建立方式", "派生输入", "说明"],
        ["Classic", "X25519 临时密钥交换", "X25519 共享秘密", "传统椭圆曲线方案，作为对照基线。"],
        ["PQC", "MLKEM 公钥封装", "MLKEM 共享秘密", "面向后量子迁移的单一 KEM 方案。"],
        ["Hybrid", "X25519 与 MLKEM 同时执行", "两类共享秘密按固定顺序组合", "兼顾传统成熟性和后量子迁移需求。"],
    ], [2.4 * cm, 4.2 * cm, 4.2 * cm, 4.6 * cm]))
    st.append(cap("表 2 三种加密模式设计"))
    st.append(p("发送方加密时首先根据所选模式执行密钥建立。Classic 模式生成临时 X25519 密钥对，并与接收方 X25519 公钥计算共享秘密；PQC 模式使用接收方 MLKEM 公钥封装，得到共享秘密和 KEM 密文；Hybrid 模式同时执行两者，并按照固定顺序组合两个共享秘密后输入 HKDF。最终得到的 32 字节密钥仅用于本次 AES-GCM 加密。"))
    st.append(h2("5.1 私钥保护方案"))
    st.append(p("接收方私钥文件不以明文保存。系统将实际私钥 JSON 序列化后，使用用户口令经 scrypt 派生 32 字节密钥，再使用 AES-GCM 加密保存。私钥外层文件只包含类型、版本、KDF 参数、salt、nonce、密文和公钥指纹。错误口令会导致认证失败，系统向用户报告私钥口令错误或私钥文件损坏。"))
    st.append(image(ASSET_DIR / "ui_02_密钥管理.png", "图 2 密钥管理页面", max_height=7.6 * cm))

    st.append(h1("6 文件格式设计"))
    st.append(p("系统设计了明确的 envelope 文件格式，使密文文件具有自描述能力，并支持后续算法迁移。文件由 magic bytes、header length、header JSON 和 ciphertext 四部分组成。解密时首先检查 magic 和 header length，再严格校验版本、模式、AEAD、KDF、参数集和必需字段。"))
    st.append(Paragraph("Magic bytes: PQHFE1<br/>Header length: 4 bytes big-endian<br/>Header JSON: UTF-8 canonical JSON<br/>Ciphertext: AES-GCM ciphertext || tag", S["CodeCN"]))
    st.append(p("Header 中保存版本、模式、算法标识、salt、nonce、X25519 临时公钥、MLKEM 密文、原文件名、原文件大小、原文 SHA-256、创建时间和元数据摘要。Header 不保存 AES 密钥、共享秘密、私钥或口令。AES-GCM 加密时使用完整 header 的规范化 JSON 作为 AAD，因此攻击者修改算法标识、nonce、salt 或 KEM 密文都会导致解密失败。"))
    if header:
        st.append(table([
            ["字段", "值"],
            ["原始文件名", str(header.get("original_filename"))],
            ["原始大小", str(header.get("original_size"))],
            ["模式", str(header.get("mode"))],
            ["参数集", str(header.get("kem_alg"))],
            ["认证加密算法", str(header.get("aead"))],
            ["密文长度", str(ct_len)],
        ], [4.0 * cm, 11.0 * cm]))
        st.append(cap("表 3 最近一次 envelope 摘要"))

    st.append(h1("7 图形界面设计与实现"))
    st.append(p("系统 UI 使用 PySide6 实现，窗口标题显示“后量子混合文件加密系统 - 作者：王宇晨”。界面采用左侧导航栏、右侧功能区和底部状态栏结构，页面包括系统概览、密钥管理、文件加密、文件解密、攻击测试、性能测试、密码证据和运行日志。每个按钮均连接到真实服务层。"))
    st.append(image(ASSET_DIR / "ui_03_文件加密.png", "图 3 文件加密页面", max_height=7.3 * cm))
    st.append(image(ASSET_DIR / "ui_04_文件解密.png", "图 4 文件解密页面", max_height=7.3 * cm))
    st.append(PageBreak())
    st.append(image(ASSET_DIR / "ui_05_攻击测试.png", "图 5 攻击测试页面", max_height=7.3 * cm))
    st.append(image(ASSET_DIR / "ui_06_性能测试.png", "图 6 性能测试页面", max_height=7.3 * cm))
    st.append(image(ASSET_DIR / "ui_07_密码证据.png", "图 7 密码证据页面", max_height=7.3 * cm))
    st.append(image(ASSET_DIR / "ui_08_运行日志.png", "图 8 运行日志页面", max_height=7.3 * cm))

    st.append(h1("8 命令行接口与服务复用"))
    st.append(p("除图形界面外，系统还提供 CLI 入口，以便自动化测试和批量实验。CLI 支持 self-check、keygen、encrypt、decrypt、attack-test 和 benchmark。这些命令均调用服务层函数，与 UI 使用同一套密码流程。"))
    st.append(Paragraph("python main.py self-check<br/>python main.py keygen --out results/demo_user --password 123456 --kem MLKEM768<br/>python main.py encrypt --mode hybrid --pub results/demo_user_public.json --in examples/sample_text.txt --out results/sample_text.enc<br/>python main.py decrypt --priv results/demo_user_private.json --password 123456 --in results/sample_text.enc --out results/sample_text.dec.txt", S["CodeCN"]))

    st.append(h1("9 测试方案与结果"))
    st.append(p("系统使用 pytest 编写自动化测试，覆盖正确性、二进制文件、篡改检测、错误私钥、错误口令、随机性、文件格式和 CLI smoke test。最终测试结果为 11 项全部通过。"))
    st.append(table([
        ["测试类别", "测试内容", "结果"],
        ["正确性", "生成密钥、加密文本文件、解密并比较 SHA-256。", "通过"],
        ["二进制文件", "加密解密二进制样例并比较 SHA-256。", "通过"],
        ["篡改检测", "修改密文最后一个字节，解密必须失败。", "通过"],
        ["错误私钥", "使用另一套私钥解密，必须失败。", "通过"],
        ["错误口令", "使用错误口令打开私钥，必须失败。", "通过"],
        ["随机性", "同一文件同一公钥加密两次，密文必须不同。", "通过"],
        ["文件格式", "magic 错误、缺字段、版本不支持必须失败。", "通过"],
        ["CLI", "self-check、keygen、encrypt、decrypt 可运行。", "通过"],
    ], [3.0 * cm, 9.7 * cm, 2.2 * cm]))
    st.append(cap("表 4 自动化测试结果"))
    st.append(h2("9.1 攻击测试"))
    st.append(table(read_attack_rows(), [5.6 * cm, 2.0 * cm, 7.2 * cm]))
    st.append(cap("表 5 攻击测试结果"))
    st.append(p("攻击测试结果表明，系统能够检测密文篡改、错误私钥和错误口令；同一文件重复加密会产生不同密文，说明随机 salt、nonce 和 KEM 封装结果正常生效。"))

    st.append(h1("10 性能测试与实验分析"))
    st.append(p("benchmark 覆盖 1KB、100KB、1MB、10MB 四种文件大小，Classic、PQC、Hybrid 三种模式，以及三种 MLKEM 参数集。每组默认重复 5 次，最终生成 180 行实验数据。"))
    st.append(table(bench_summary(), [4.2 * cm, 10.8 * cm]))
    st.append(cap("表 6 性能测试摘要"))
    st.append(image(ASSET_DIR / "paper_encryption_time_by_mode.png", "图 9 不同模式平均加密耗时对比", max_height=7.2 * cm))
    st.append(PageBreak())
    st.append(image(ASSET_DIR / "paper_total_time_by_file_size.png", "图 10 不同文件大小下总加密耗时变化", max_height=7.2 * cm))
    st.append(p("从实验现象看，小文件加密时 KEM、HKDF 和 Python 调度开销占比较高；文件增大后，AES-GCM 对文件内容的处理时间占比上升。Hybrid 模式需要同时执行 X25519 与 MLKEM，因此在密钥建立阶段通常比单一模式开销更高。由于本实验在单台计算机上完成，具体数值受 CPU、内存、Python 运行环境和第三方库实现影响。"))

    st.append(h1("11 安全性分析"))
    st.append(h2("11.1 安全目标"))
    st.append(bullets([
        "机密性：未持有接收方私钥的攻击者无法恢复文件明文。",
        "完整性：密文或认证绑定的 header 被修改时，AES-GCM 解密认证失败。",
        "密钥隔离：每次加密使用新的随机 salt、nonce 和 KEM 结果派生会话密钥。",
        "私钥静态保护：私钥文件使用口令派生密钥后加密保存。",
        "证据可展示：系统记录算法标识、字段长度和哈希值，便于课程答辩说明。",
    ]))
    st.append(h2("11.2 适用范围与限制"))
    st.append(nums([
        "本系统面向课程设计和原型验证，主要用于展示后量子混合加密流程和工程实现方法。",
        "系统安全性依赖第三方密码库的正确实现和运行环境的可信性。",
        "系统不实现身份认证、证书链验证和复杂的多用户信任管理。",
        "系统不解决终端主机被入侵、恶意软件读取口令或篡改程序的问题。",
        "私钥口令强度由用户决定，弱口令会降低私钥文件的离线抗猜测能力。",
        "benchmark 结果只代表当前机器环境，不作为跨平台性能结论。",
    ]))

    st.append(h1("12 创新点总结"))
    st.append(nums([
        "引入 MLKEM 后量子密钥封装机制，提高系统面对未来量子攻击时的安全性。",
        "采用 X25519 与 MLKEM 混合密钥协商结构，兼顾传统密码成熟性与后量子安全迁移需求。",
        "使用 HKDF 对多源共享秘密进行密钥派生，避免直接拼接密钥用于加密。",
        "使用 AES-GCM 实现认证加密，同时保证机密性和完整性。",
        "设计版本化 envelope 文件格式，支持密码敏捷性。",
        "设计完整 UI、攻击测试与性能测试模块，使系统具有可演示性和可验证性。",
    ]))

    st.append(h1("13 总结与展望"))
    st.append(p("本文完成了一个后量子混合文件加密系统的设计与实现。系统围绕 MLKEM、X25519、HKDF 和 AES-GCM 构建，实现了密钥管理、文件加解密、认证失败处理、攻击测试、性能测试、图表导出、CLI 和桌面 UI。通过自动化测试和综合功能验收可知，系统能够正确完成文本与二进制文件加解密，并能够检测篡改、错误私钥和错误口令。"))
    st.append(p("后续可继续扩展的方向包括：加入证书或公钥认证机制、实现大文件流式加密、增加密钥生命周期管理、支持更多后量子算法、完善跨平台打包和提供更严格的密码库供应链验证。总体而言，本系统达到了数字密码技术课程设计中可运行、可演示、可测试、可复现的目标。"))

    st.append(h1("参考文献"))
    st.append(nums([
        "National Institute of Standards and Technology. FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard.",
        "Langley A., Hamburg M., Turner S. RFC 7748: Elliptic Curves for Security.",
        "Krawczyk H., Eronen P. RFC 5869: HMAC-based Extract-and-Expand Key Derivation Function.",
        "National Institute of Standards and Technology. SP 800-38D: Recommendation for Galois/Counter Mode.",
        "Python Cryptography Authority. cryptography documentation.",
        "Open Quantum Safe Project. liboqs and liboqs-python documentation.",
    ]))
    return st


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.7 * cm,
        title="面向后量子安全的混合文件加密系统设计与实现",
        author="王宇晨",
    )
    doc.build(story(), onFirstPage=footer, onLaterPages=footer)
    print(PDF_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
