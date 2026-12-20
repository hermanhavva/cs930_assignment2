"""Build the four-page report from saved, reproducible experiment results."""

import json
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
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results" / "experiment.json"
OUTPUT = ROOT / "report" / "report.pdf"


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


def main() -> None:
    data = json.loads(DATA.read_text())
    params = data["parameters"]
    attack = data["attack"]
    rejection = data["rejection"]
    reuse = data["mask_reuse"]
    font = "Helvetica"
    base = ParagraphStyle("base", fontName=font, fontSize=9.5, leading=13, spaceAfter=5)
    heading = ParagraphStyle(
        "heading",
        parent=base,
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        spaceBefore=5,
        spaceAfter=5,
    )
    title = ParagraphStyle(
        "title",
        parent=base,
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        spaceAfter=8,
    )
    caption = ParagraphStyle(
        "caption",
        parent=base,
        fontSize=9.5,
        leading=13,
        spaceAfter=5,
    )
    small = ParagraphStyle("small", parent=base, fontSize=8.5, leading=11.5)
    story = []

    def p(text: str, style=base) -> None:
        story.append(Paragraph(text, style))

    def h(text: str) -> None:
        p(text, heading)

    def eq(formula: str) -> None:
        story.extend((Spacer(1, 3), equation(formula), Spacer(1, 8)))

    p("Rejection sampling in a toy Fiat-Shamir signature", title)
    p("Task 2, Profile A, Scenario 2.1 | Herman Havva")
    h("1. Model and scope")
    p(
        "This experiment implements the assignment's integer-vector teaching model, not ML-DSA. "
        "A public matrix A has size 16 x 8 over residues modulo q = 1009. The secret s has eight "
        "coordinates in [-3, 3]; each fresh mask y has coordinates in [-20, 20]. "
        "The public value and signing equations are:"
    )
    eq(r"t=As\ \mathrm{mod}\ q,\qquad w=Ay\ \mathrm{mod}\ q")
    eq(r"c=H(w,\mu)\in\{-1,+1\},\qquad z=y+cs")
    p(
        "Verification recomputes the challenge from A z - c t modulo q and checks the response "
        "bound. SHA-256 encodes the challenge; NumPy default_rng generates masks and keys."
    )
    h("2. Why the unprotected response leaks")
    p(
        "On each signing attempt, NumPy default_rng draws a fresh eight-coordinate mask y. "
        "Each coordinate is sampled independently and uniformly from the integers -20 through "
        "20 (the upper endpoint is included). The recorded run seed makes this sequence "
        "reproducible. The challenge c is computed from the message and w by hashing; it is "
        "not drawn independently."
    )
    p(
        "Since c is +1 or -1, multiplying the response by c leaves the secret as a fixed "
        "offset (c squared is 1):"
    )
    eq(r"cz=cy+s")
    p(
        "For example, a secret coordinate of 2, mask coordinate of 5, and challenge of -1 "
        "produce a response coordinate of 3 and a signed response of -3."
    )
    p(
        "If the hash signs behave like random signs, c y stays roughly centered around zero. "
        "Averaging many signed responses therefore approaches s. Their coordinatewise "
        "minimum and maximum approach s - 20 and s + 20, so their midpoint also approaches s. "
        "This random-sign approximation motivates the estimators; the experiment measures how "
        "well they work."
    )
    eq(
        r"\hat{s}_{\mathrm{mean}}=\mathrm{round}\!\left(\frac{1}{K}"
        r"\sum_{i=1}^{K}c_i z_i\right)"
    )
    eq(
        r"\hat{s}_{\mathrm{mid},j}=\mathrm{round}\!\left("
        r"\frac{\min_i(c_i z_{i,j})+\max_i(c_i z_{i,j})}{2}\right)"
    )
    p("Rounding uses ties-to-even.")
    p(
        "We compare two signing modes. Without rejection, we keep the first response. With "
        "rejection (the protected run), we discard a response if any coordinate exceeds 17 in "
        "absolute value, then draw a fresh mask for the same message. Only an accepted response "
        "is released. The accepted interval [-17, 17] fits inside the possible mask interval "
        "for every secret coordinate. In the idealized independent-challenge model, each "
        "coordinate has 35 accepted values out of 41 mask values. Accepted signed responses "
        "also lie in [-17, 17], with their extremes centered near zero rather than s."
    )
    eq(r"\Pr[\mathrm{accept}]=\left(\frac{35}{41}\right)^8\approx 28.20\%")
    h("3. Method")
    p(
        f"For each of {attack['seed_count']} seeds (0 to {attack['seed_count'] - 1}), we generated "
        "one key and 3,000 signatures on distinct messages without rejection. The six K values "
        "use nested prefixes of each run. We separately generated 5,000 accepted signatures "
        f"with fixed seed {rejection['seed']}. Raw summaries, parameters, and exact seeds are "
        "saved in results/experiment.json."
    )
    story.append(PageBreak())

    h("4. Attack without rejection")
    chart = Image(str(ROOT / "results" / "recovery.png"), width=425, height=240)
    story.append(chart)
    p(
        "Figure 1. Horizontal axis (log scale): signatures K collected for each key. Vertical axis: correct "
        "secret coordinates divided by eight, averaged over 100 keys. Blue is the sample mean; "
        "orange is the midpoint. Both use the same unprotected signatures. A higher line means "
        "more secret coordinates were recovered, not a higher whole-key success rate.",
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
    table = Table(table_data, colWidths=[150, 90, 110], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
                ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#4a6580")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTNAME", (0, 0), (-1, -1), font),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 12))
    p(
        "At K = 500, the orange midpoint line reaches 100%: it recovered all eight coordinates "
        "for every key. The blue mean line is at 63.4% of coordinates on average. The midpoint "
        "is faster here because extreme values of a bounded mask appear after relatively few "
        "samples. The sample mean retains random-mask noise that falls roughly with the "
        "inverse square root of K."
    )
    story.append(PageBreak())

    h("5. Rejection sampling and mask reuse")
    story.append(Image(str(ROOT / "results" / "histograms.png"), width=425, height=161))
    p(
        f"Figure 2. One coordinate (j = {rejection['histogram_coordinate']}) of signed response "
        f"c z, where the true secret coordinate is "
        f"{rejection['secret'][rejection['histogram_coordinate']]}. Horizontal axis: its integer "
        "value. Vertical axis: how many of 5,000 signatures have that value. Both panels use "
        "the same key but different messages and masks. Left: first response kept; values are "
        "shifted by the secret. Right: only responses passing rejection; values are centered at zero.",
        caption,
    )
    h("Reading the protected run")
    p(
        f"For one fixed key, we requested {rejection['accepted_count']:,} accepted signatures. "
        f"Signing took {rejection['attempts']:,} attempts in total, counting discarded responses: "
        f"{rejection['empirical_acceptance']:.2%} were accepted, close to the "
        f"{rejection['theoretical_acceptance']:.2%} prediction. On those accepted signatures, "
        "both estimators guessed [0, 0, 0, 0, 0, 0, 0, 0], whereas the true secret was "
        f"{rejection['secret']}. The attacks failed on this fixed seed; the experiment ran as "
        "intended. This observation does not establish failure for every key."
    )
    h("Bonus: repeating a mask")
    p(
        "If the same y is used twice with different challenges, subtracting the responses "
        "cancels the mask:"
    )
    eq(r"z_1-z_2=(c_1-c_2)s,\qquad s=\frac{z_1-z_2}{c_1-c_2}")
    p(
        f"Seed {reuse['seed']} found two opposite-challenge signatures after "
        f"{reuse['mask_trials']} mask candidates. Both met the protected response bound, "
        f"and the recovered vector equaled {reuse['recovered_secret']}. Rejection alone does "
        "not repair mask reuse."
    )
    story.append(PageBreak())

    h("6. Validation and interpretation")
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
        "The public key equation above has no error term. With a full-rank A, ordinary "
        "linear algebra modulo q can recover s directly, regardless of rejection sampling. "
        "Also, a one-bit challenge gives weak message binding: an altered message can "
        "produce the same challenge with about 1/2 probability. These simplifications are "
        "specified by the assignment; the measured protection concerns only the two "
        "signature-based estimators. ML-DSA uses polynomial modules, a much larger "
        "challenge space, and further checks. This experiment makes no claim about breaking "
        "or validating a production ML-DSA implementation."
    )
    h("7. Sources")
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
    h("8. AI use and manual verification")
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
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=18 * mm,
        title="Rejection sampling in a toy Fiat-Shamir signature",
        author="Herman Havva",
    )

    def footer(canvas, document) -> None:
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#526477"))
        canvas.drawString(18 * mm, 12 * mm, "CS930 | Rejection sampling experiment | Review draft")
        canvas.drawRightString(A4[0] - 18 * mm, 12 * mm, str(document.page))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Built {OUTPUT}")


if __name__ == "__main__":
    main()
