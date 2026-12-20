"""Build the four-page report from saved, reproducible experiment results."""

import json
from pathlib import Path
from statistics import mean

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results" / "experiment.json"
OUTPUT = ROOT / "report" / "report.pdf"


def register_font() -> str:
    candidates = (
        Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    )
    for path in candidates:
        if path.exists():
            pdfmetrics.registerFont(TTFont("ReportFont", str(path)))
            return "ReportFont"
    return "Helvetica"


def main() -> None:
    data = json.loads(DATA.read_text())
    params = data["parameters"]
    attack = data["attack"]
    rejection = data["rejection"]
    reuse = data["mask_reuse"]
    font = register_font()
    base = ParagraphStyle("base", fontName=font, fontSize=9.4, leading=13.3, spaceAfter=7)
    heading = ParagraphStyle(
        "heading",
        parent=base,
        fontSize=13,
        leading=17,
        spaceBefore=11,
        spaceAfter=6,
        textColor=colors.HexColor("#183e63"),
    )
    title = ParagraphStyle(
        "title",
        parent=base,
        fontSize=19,
        leading=23,
        spaceAfter=13,
        textColor=colors.HexColor("#183e63"),
    )
    caption = ParagraphStyle(
        "caption",
        parent=base,
        fontSize=8.5,
        leading=11,
        alignment=TA_CENTER,
        spaceAfter=10,
    )
    small = ParagraphStyle("small", parent=base, fontSize=8.5, leading=11.5)
    story = []

    def p(text: str, style=base) -> None:
        story.append(Paragraph(text, style))

    def h(text: str) -> None:
        p(text, heading)

    p("Rejection sampling in a toy Fiat-Shamir signature", title)
    p("CS930 Applied Post-Quantum Cryptography, Task 2 - Profile A, Scenario 2.1")
    h("Model and scope")
    p(
        "This experiment implements the assignment's integer-vector teaching model, not ML-DSA. "
        "A public matrix A has size 16 x 8 over residues modulo q = 1009. The secret s has eight "
        "coordinates in [-3, 3], and the public value is t = A s mod q. Each fresh mask y has "
        "coordinates in [-20, 20]. For message mu, compute w = A y mod q, a signed one-bit "
        "challenge c = H(w, mu), and response z = y + c s. Verification recomputes "
        "H(A z - c t mod q, mu) and checks the response bound. SHA-256 encodes the challenge; "
        "NumPy default_rng generates masks and keys."
    )
    h("Why the unprotected response leaks")
    p(
        "Because c is either -1 or +1, multiplying the response by c gives "
        "<b>c z = c y + s</b>. With fresh approximately symmetric masks, the average of many "
        "c z values approaches s. For each coordinate, the midpoint between the observed "
        "minimum and maximum also approaches s as the mask range fills in. We round both "
        "estimates to the nearest integer, using ties-to-even."
    )
    p(
        "For a protected signature we retry with a fresh mask until the largest absolute "
        "coordinate of z is at most B - eta = 17. The entire accepted interval [-17, 17] fits "
        "inside the possible mask interval for every secret coordinate. In the idealized "
        "independent-challenge model, each coordinate then has 35 accepted values out of "
        "41 mask values, giving (35/41)<super>8</super> = 28.20%."
    )
    h("Method")
    p(
        f"For each of {attack['seed_count']} seeds (0 to {attack['seed_count'] - 1}), we generated "
        "one key and 3,000 signatures on distinct messages without rejection. The six K values "
        "use nested prefixes of each run. We separately generated 5,000 accepted signatures "
        f"with fixed seed {rejection['seed']}. Raw summaries, parameters, and exact seeds are "
        "saved in results/experiment.json."
    )
    story.append(PageBreak())

    p("Attack without rejection", title)
    chart = Image(str(ROOT / "results" / "recovery.png"), width=496, height=280)
    story.append(chart)
    p(
        "Figure 1. Mean fraction of the eight secret coordinates recovered across independent "
        "keys. Each K is the number of signatures per key; the two methods see the same samples.",
        caption,
    )
    table_data = [["K", "Mean", "Midpoint"]]
    for count in attack["sample_counts"]:
        rows = [r for r in attack["records"] if r["samples"] == count]
        table_data.append(
            [
                f"{count:,}",
                f"{mean(r['mean_correct'] for r in rows) / params['n']:.1%}",
                f"{mean(r['midpoint_correct'] for r in rows) / params['n']:.1%}",
            ]
        )
    table = Table(table_data, colWidths=[100, 100, 100], hAlign="CENTER")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5edf4")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#c5d2dc")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), font),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 12))
    p(
        "The midpoint is faster here because the edge values of a bounded uniform mask "
        "appear after relatively few samples. The sample mean still has random-mask noise "
        "that falls roughly as 1/sqrt(K). At K = 500, the midpoint recovered every coordinate "
        "for all 100 keys; the mean recovered 63.4% of coordinates on average. These are "
        "coordinate fractions, not whole-key success rates."
    )
    story.append(PageBreak())

    p("Rejection sampling and mask reuse", title)
    story.append(Image(str(ROOT / "results" / "histograms.png"), width=496, height=188))
    p(
        f"Figure 2. Distribution of c z[j] for coordinate j = {rejection['histogram_coordinate']} "
        f"(secret coordinate {rejection['secret'][rejection['histogram_coordinate']]}). "
        "Each panel has 5,000 signatures from the same key.",
        caption,
    )
    h("Protected estimates")
    p(
        f"The protected run accepted {rejection['accepted_count']:,} signatures in "
        f"{rejection['attempts']:,} attempts: {rejection['empirical_acceptance']:.2%}, "
        f"versus {rejection['theoretical_acceptance']:.2%} predicted. "
        "Both estimators returned [0, 0, 0, 0, 0, 0, 0, 0], while the actual secret was "
        f"{rejection['secret']}. This is a fixed-seed observation. The histogram shows the "
        "secret-dependent shift before rejection and the common centered range after it."
    )
    h("Bonus: repeating a mask")
    p(
        "If the same y is used twice with different challenges, subtracting the responses "
        "cancels the mask: z1 - z2 = (c1 - c2) s. Thus s = (z1 - z2)/(c1 - c2), exactly. "
        f"Seed {reuse['seed']} found two opposite-challenge signatures after "
        f"{reuse['mask_trials']} mask candidates. Both met the protected response bound, "
        f"and the recovered vector equaled {reuse['recovered_secret']}. Rejection alone does "
        "not repair mask reuse."
    )
    story.append(PageBreak())

    p("Validation and interpretation", title)
    h("Checks")
    p(
        "Automated tests cover key and verification equations, response bounds, altered "
        "messages with opposite hash challenges, invalid shapes and masks, estimator "
        "arithmetic, deterministic reruns, the 5,000-accepted-signature result, and exact "
        "recovery from a reused mask. The saved run used 100 seeds; all tests and Ruff "
        "checks passed. The README gives the exact commands."
    )
    h("Limits of this teaching model")
    p(
        "The public key t = A s mod q has no error term. With a full-rank A, ordinary "
        "linear algebra modulo q can recover s directly, regardless of rejection sampling. "
        "Also, a one-bit challenge gives weak message binding: an altered message can "
        "produce the same challenge with about 1/2 probability. These simplifications are "
        "specified by the assignment; the measured protection concerns only the two "
        "signature-based estimators. ML-DSA uses polynomial modules, a much larger "
        "challenge space, and further checks. This experiment makes no claim about breaking "
        "or validating a production ML-DSA implementation."
    )
    h("Sources")
    p(
        "[1] CS930 APQC Task 2, Profile A, Scenario 2.1, course assignment (2026).<br/>"
        "[2] NIST, FIPS 204, Sections 3.3-3.4 and Algorithm 7 (2024): "
        "https://doi.org/10.6028/NIST.FIPS.204<br/>"
        "[3] V. Lyubashevsky, Fiat-Shamir With Aborts, ASIACRYPT (2009): "
        "https://doi.org/10.1007/978-3-642-10366-7_35<br/>"
        "[4] CRYSTALS-Dilithium specification, version 3.1 (2021): "
        "https://pq-crystals.org/dilithium/data/dilithium-specification-round3-20210208.pdf",
        small,
    )
    h("AI use and manual verification")
    p(
        "Model: OpenAI GPT-6 (Codex), December 2026. AI assisted with Python code, tests, "
        "plots, and report drafting. We corrected an initial test that assumed every changed "
        "message would fail verification; the one-bit challenge makes that false. We checked "
        "the formulas against the assignment and FIPS 204, reran the fixed-seed experiment, "
        "inspected the plots, and ran the documented tests and linter. Student verification "
        "and the narrated video are still pending; those steps should be completed before submission."
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=47,
        rightMargin=47,
        topMargin=45,
        bottomMargin=48,
    )

    def footer(canvas, document) -> None:
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#647487"))
        canvas.drawString(47, 27, "CS930 Task 2 | Profile A, Scenario 2.1")
        canvas.drawRightString(A4[0] - 47, 27, str(document.page))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Built {OUTPUT}")


if __name__ == "__main__":
    main()
