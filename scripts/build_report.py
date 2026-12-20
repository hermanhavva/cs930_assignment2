"""Build the four-page PDF from report/report.md and saved experiment results."""

import json
import re
from html import escape
from io import BytesIO
from pathlib import Path
from statistics import mean

from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import math_to_image
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "report" / "report.md"
DATA = ROOT / "results" / "experiment.json"
OUTPUT = ROOT / "report" / "report.pdf"
TOKEN = re.compile(r"\{\{([a-z_0-9]+)\}\}")


def equation(formula: str) -> Image:
    png = BytesIO()
    math_to_image(
        f"${formula}$",
        png,
        prop=FontProperties(size=11),
        dpi=180,
        format="png",
    )
    png.seek(0)
    with PILImage.open(png) as rendered:
        width, height = rendered.size
    scale = min(72 / 180, 470 / width)
    png.seek(0)
    image = Image(png, width=width * scale, height=height * scale)
    image.hAlign = "CENTER"
    return image


def results_table(attack: dict, protected: dict, dimension: int) -> str:
    lines = [
        "| K | No rej. mean | No rej. midpoint | Rej. mean | Rej. midpoint |",
        "| --- | --- | --- | --- | --- |",
    ]
    for count in attack["sample_counts"]:
        rows = [row for row in attack["records"] if row["samples"] == count]
        protected_rows = [row for row in protected["records"] if row["samples"] == count]
        lines.append(
            f"| {count:,} | {mean(row['mean_correct'] for row in rows) / dimension:.1%} | "
            f"{mean(row['midpoint_correct'] for row in rows) / dimension:.1%} | "
            f"{mean(row['mean_correct'] for row in protected_rows) / dimension:.1%} | "
            f"{mean(row['midpoint_correct'] for row in protected_rows) / dimension:.1%} |"
        )
    return "\n".join(lines)


def values(data: dict) -> dict[str, str]:
    attack = data["attack"]
    protected = data["protected_attack"]
    rejection = data["rejection"]
    reuse = data["mask_reuse"]
    dimension = data["parameters"]["n"]
    at_500 = [row for row in attack["records"] if row["samples"] == 500]
    at_3000 = [row for row in attack["records"] if row["samples"] == 3000]
    protected_at_3000 = [row for row in protected["records"] if row["samples"] == 3000]
    zero_baseline = mean(sum(value == 0 for value in row["secret"]) for row in at_3000)
    return {
        "seed_count": str(attack["seed_count"]),
        "last_seed": str(attack["seed_count"] - 1),
        "rejection_seed": str(rejection["seed"]),
        "accepted_count": f"{rejection['accepted_count']:,}",
        "results_table": results_table(attack, protected, dimension),
        "mean_500": f"{mean(row['mean_correct'] for row in at_500) / dimension:.1%}",
        "midpoint_500": f"{mean(row['midpoint_correct'] for row in at_500) / dimension:.1%}",
        "full_key_count_500": str(sum(row["midpoint_correct"] == dimension for row in at_500)),
        "mean_3000": f"{mean(row['mean_correct'] for row in at_3000) / dimension:.1%}",
        "midpoint_3000": f"{mean(row['midpoint_correct'] for row in at_3000) / dimension:.1%}",
        "protected_mean_3000": (
            f"{mean(row['mean_correct'] for row in protected_at_3000) / dimension:.1%}"
        ),
        "protected_midpoint_3000": (
            f"{mean(row['midpoint_correct'] for row in protected_at_3000) / dimension:.1%}"
        ),
        "zero_baseline": f"{zero_baseline / dimension:.2%}",
        "mean_whole_keys_3000": str(sum(row["mean_correct"] == dimension for row in at_3000)),
        "midpoint_whole_keys_3000": str(
            sum(row["midpoint_correct"] == dimension for row in at_3000)
        ),
        "protected_mean_whole_keys_3000": str(
            sum(row["mean_correct"] == dimension for row in protected_at_3000)
        ),
        "protected_midpoint_whole_keys_3000": str(
            sum(row["midpoint_correct"] == dimension for row in protected_at_3000)
        ),
        "protected_campaign_attempts": f"{protected['total_attempts']:,}",
        "protected_campaign_accepted": f"{protected['seed_count'] * 3000:,}",
        "protected_campaign_rate": (
            f"{protected['seed_count'] * 3000 / protected['total_attempts']:.2%}"
        ),
        "histogram_coordinate": str(rejection["histogram_coordinate"]),
        "histogram_secret": str(rejection["secret"][rejection["histogram_coordinate"]]),
        "attempts": f"{rejection['attempts']:,}",
        "empirical_acceptance": f"{rejection['empirical_acceptance']:.2%}",
        "theoretical_acceptance": f"{rejection['theoretical_acceptance']:.2%}",
        "mean_estimate": str(rejection["mean_estimate"]),
        "midpoint_estimate": str(rejection["midpoint_estimate"]),
        "secret": str(rejection["secret"]),
        "reuse_seed": str(reuse["seed"]),
        "mask_trials": str(reuse["mask_trials"]),
        "recovered_secret": str(reuse["recovered_secret"]),
    }


def render_tokens(source: str, substitutions: dict[str, str]) -> str:
    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in substitutions:
            raise ValueError(f"Unknown report data field: {name}")
        return substitutions[name]

    return TOKEN.sub(replace, source)


def inline(source: str) -> str:
    result = escape(source)
    result = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
        r'<link href="\2" color="#2962a3"><u>\1</u></link>',
        result,
    )
    result = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", result)
    return re.sub(r"`([^`]+)`", r'<font face="Courier" size="8">\1</font>', result)


def build_story(markdown: str, styles: dict[str, ParagraphStyle]) -> list:
    story = []
    lines = markdown.splitlines()
    paragraph = []

    def flush() -> None:
        if not paragraph:
            return
        is_sources = paragraph[0].startswith("[1]")
        separator = "<br/>" if is_sources else " "
        content = separator.join(inline(line.strip()) for line in paragraph)
        style = (
            styles["small"]
            if is_sources
            else styles["caption" if content.startswith("Figure ") else "base"]
        )
        story.append(Paragraph(content, style))
        paragraph.clear()

    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            flush()
        elif line == "<!-- pagebreak -->":
            flush()
            story.append(PageBreak())
        elif line.startswith("# "):
            flush()
            story.append(Paragraph(inline(line[2:]), styles["title"]))
        elif line.startswith(("## ", "### ")):
            flush()
            text = line.split(" ", 1)[1]
            story.append(Paragraph(inline(text), styles["heading"]))
        elif line.startswith("$$") and line.endswith("$$"):
            flush()
            story.extend((Spacer(1, 3), equation(line[2:-2]), Spacer(1, 8)))
        elif line.startswith("```"):
            flush()
            code = []
            index += 1
            while index < len(lines) and not lines[index].startswith("```"):
                code.append(lines[index])
                index += 1
            if index == len(lines):
                raise ValueError("Unclosed code block in report Markdown")
            story.append(Preformatted("\n".join(code), styles["code"], maxLineLength=98))
        elif line.startswith("!["):
            flush()
            image_path = line.split("](", 1)[1].rstrip(")")
            width, height = (425, 350) if "recovery" in image_path else (425, 161)
            if "rejection_window" in image_path:
                with PILImage.open((SOURCE.parent / image_path).resolve()) as source_image:
                    height = width * source_image.height / source_image.width
            story.append(
                Image(str((SOURCE.parent / image_path).resolve()), width=width, height=height)
            )
        elif line.startswith("| "):
            flush()
            rows = []
            while index < len(lines) and lines[index].strip().startswith("| "):
                cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(set(cell) <= {"-", " ", ":"} for cell in cells):
                    rows.append(cells)
                index += 1
            table = Table(rows, colWidths=[55, 95, 105, 85, 105], hAlign="LEFT")
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
                        ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#4a6580")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ]
                )
            )
            story.extend((table, Spacer(1, 12)))
            continue
        else:
            paragraph.append(line)
        index += 1
    flush()
    return story


def main() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    markdown = render_tokens(SOURCE.read_text(encoding="utf-8"), values(data))
    base = ParagraphStyle("base", fontName="Helvetica", fontSize=9.5, leading=13, spaceAfter=5)
    styles = {
        "base": base,
        "heading": ParagraphStyle(
            "heading",
            parent=base,
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            spaceBefore=5,
            spaceAfter=5,
        ),
        "title": ParagraphStyle(
            "title", parent=base, fontName="Helvetica-Bold", fontSize=20, leading=24, spaceAfter=8
        ),
        "caption": ParagraphStyle("caption", parent=base, spaceAfter=5),
        "code": ParagraphStyle("code", fontName="Courier", fontSize=8, leading=11, spaceAfter=7),
        "small": ParagraphStyle("small", parent=base, fontSize=8.5, leading=11.5),
    }

    def footer(canvas, document) -> None:
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#526477"))
        canvas.drawString(18 * mm, 12 * mm, "CS930 | Rejection sampling experiment | Review draft")
        canvas.drawRightString(A4[0] - 18 * mm, 12 * mm, str(document.page))

    document = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=18 * mm,
        title="Rejection sampling in a toy Fiat-Shamir signature",
        author="Herman Havva",
    )
    document.build(build_story(markdown, styles), onFirstPage=footer, onLaterPages=footer)
    print(f"Built {OUTPUT} from {SOURCE}")


if __name__ == "__main__":
    main()
