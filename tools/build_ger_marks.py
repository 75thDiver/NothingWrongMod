"""Rebuild Reichstag vector marks and their DDS click areas. Run from repo root."""
from io import BytesIO
from pathlib import Path
import cairosvg
from PIL import Image, ImageDraw, ImageFont

BASE = Path("gfx/interface/nw_reichstag")
KEYS = "kpd spd fvp centre dnvp bvp rhein farm westarp nlp city christ council peace union nation".split()
LABELS = "KPD SPD FVP DZP DNVP BVP RFB DBL KVP NLP LfS CAB BAR DLB NEB NRB".split()
W, G, R, B, N, K, V = "#fff6de", "#ffcb48", "#d52032", "#1466a0", "#132741", "#181719", "#12603f"


def path(d, fill, edge="none", width=4):
    return f'<path d="{d}" fill="{fill}" stroke="{edge}" stroke-width="{width}" stroke-linejoin="round" fill-rule="evenodd"/>'


def gear(color):
    teeth = ''.join(f'<path transform="rotate({a} 50 50)" d="M43 3H57L60 23H40Z"/>' for a in range(0, 360, 30))
    return f'<g fill="{color}">{teeth}<circle cx="50" cy="50" r="39"/></g>'


def artwork():
    # Coordinates on a 100-unit square, including the optical margin.
    m = {}
    m["spd"] = path("M3 3H97V97H3Z", "#e3000f") + path(
        "M34 32Q8 25 8 43C8 56 26 53 26 59Q26 64 9 59V68Q36 76 36 58C36 44 18 47 18 41Q18 36 34 41Z "
        "M39 31H52C72 31 72 58 52 58H49V69H39Z M49 39V50H51C59 50 59 39 51 39Z "
        "M68 31H77C101 31 101 69 77 69H68Z M77 40V60C88 60 88 40 77 40Z", "#ffffff")
    m["fvp"] = path("M6 80H86L94 95H3Z", G) + path("M20 69Q18 20 94 4L87 29 62 42 81 40 66 58 44 61 54 67Z", B, W, 5) + path("M13 85L76 23 25 86Z", W)
    m["centre"] = path("M5 31Q25 23 50 42Q75 23 95 31V85Q74 79 50 94Q26 79 5 85Z", N, G, 5) + path("M11 25Q30 23 44 36V79Q29 68 11 70Z M89 25Q70 23 56 36V79Q71 68 89 70Z", W) + path("M43 5H57V19H74V32H57V87L50 93 43 87V32H26V19H43Z", G, N, 3)
    shield = "M11 7H89V48Q89 79 50 96Q11 79 11 48Z"
    m["bvp"] = path(shield, W) + f'<clipPath id="s">{path(shield,W)}</clipPath><g clip-path="url(#s)">' + ''.join(
        path(f"M{x} {y}l21 24 -5 24 -21 -24Z", B) for y in (-16,32,80) for x in range(-48+y//3,111,26)) + '</g>' + path(shield, "none", W, 5)
    m["rhein"] = path("M4 13H14V22H23V13H33V22H42V13H48V34L42 40V86H7V40L4 34Z M62 25H71V34H80V25H95V45L92 49V86H65V49L62 45Z", V, W, 4) + path("M55 39Q79 55 54 67T97 93H22Q2 78 36 66T55 39", "#77dafa", W, 4) + path("M18 45H29V63H18Z M74 50H83V64H74Z", W)
    grain = path("M50 6Q65 22 50 33Q35 22 50 6 M33 26Q49 30 49 46Q33 44 33 26 M67 26Q51 30 51 46Q67 44 67 26 M33 44Q49 48 49 64Q33 62 33 44 M67 44Q51 48 51 64Q67 62 67 44 M47 60H53V91H47Z", G)
    m["farm"] = '<ellipse cx="50" cy="50" rx="39" ry="47" fill="#115132" stroke="#f8dfa1" stroke-width="4"/>' + grain + path("M15 44Q42 55 48 84Q20 78 15 44 M85 44Q58 55 52 84Q80 78 85 44", W)
    m["westarp"] = path("M6 73Q50 58 94 73V87H6Z", "#8d1c3e", G, 4) + path("M14 39Q15 12 50 24Q85 12 86 39L72 66H28Z", "#9d2048", G, 6) + path("M46 3H54V10H63V17H54V42L68 29 72 49 96 30 80 68H20L4 30 28 49 32 29 46 42V17H37V10H46Z", G) + path("M50 44L57 53 50 62 43 53Z", R)
    # Winged wheel for trade and industry.
    m["nlp"] = path("M2 14H35L50 40 65 14H98L90 27H71L66 34H87L79 46H62L58 53H75L67 65H33L25 53H42L38 46H21L13 34H34L29 27H10Z", G) + '<circle cx="50" cy="63" r="29" fill="#133567" stroke="#ffcb48" stroke-width="7"/>' + path("M46 35H54V56L72 45 76 52 58 63 76 74 72 81 54 70V90H46V70L28 81 24 74 42 63 24 52 28 45 46 56Z", W)
    m["city"] = path("M8 37H25V48H36V26L50 9 64 26V48H75V37H92V88H61V71A11 11 0 0 0 39 71V88H8Z", R, W, 5) + path("M3 32L17 13 31 32Z M69 32L83 13 97 32Z M45 29H55V47H45Z M16 52H24V66H16Z M76 52H84V66H76Z", W)
    m["christ"] = gear(W) + path("M50 13L78 25V55Q76 73 50 87Q24 73 22 55V25Z", "#872749") + path("M44 23H56V37H71V49H56V73H44V49H29V37H44Z", W)
    m["council"] = path("M3 42L50 4 97 42V92H3Z", R, W, 4) + path("M12 81V57L36 42V57L61 42V57H69L71 27H82L86 81Z", W) + path("M19 66H31V75H19Z M41 66H53V75H41Z M63 66H75V75H63Z", K)
    m["peace"] = path("M4 32Q27 35 45 45L33 8Q57 15 64 41Q76 28 83 39L96 42 83 49Q77 79 43 75L16 92 21 73 6 65 34 61Q14 55 4 32Z", W, "#529ecd", 4) + path("M86 46Q70 68 92 86L91 71 97 60 86 65Z", "#8cc959")
    # Two interlocking links, with one crossover restored in front.
    m["union"] = '<g transform="rotate(-35 50 50)" fill="none">' + ''.join(
        f'<rect x="{x}" y="29" width="54" height="42" rx="20" stroke="{c}" stroke-width="{w}"/>'
        for x,tint in [(5,G),(41,W)] for c,w in [(N,17),(tint,11)]) + '<path d="M27 29H38Q52 29 57 42" stroke="#132741" stroke-width="17"/><path d="M24 29H38Q52 29 57 42" stroke="#ffcb48" stroke-width="11"/></g>'
    m["nation"] = path("M7 30H93V55Q93 78 50 96Q7 78 7 55Z", K, W, 4) + path("M9 49H91Q91 63 86 69H14Q9 63 9 49Z",R) + path("M14 69H86Q76 83 50 94Q24 83 14 69Z",G) + path("M38 53H62L56 90H44Z M30 40H70V52H30Z", W,K,4) + path("M37 39Q24 30 39 15L42 25Q54 18 50 3Q78 22 63 39Z",G,K,3)
    return m


def render(mark, size):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">{mark}</svg>'
    raw = cairosvg.svg2png(bytestring=svg.encode(), output_width=size*5, output_height=size*5)
    return Image.open(BytesIO(raw)).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)


def build():
    marks = artwork()
    sheet = Image.new("RGB", (792, 820), "#171e24")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 15)
    for i, key in enumerate(KEYS):
        row = BASE / f"row_{key}.dds"
        if key in marks:
            icon = render(marks[key], 24)
            large = render(marks[key], 56)
            button = Image.new("RGBA", (179, 24), (0, 0, 0, 2))
            button.paste(icon)
            button.save(row)
            render(marks[key], 22).save(BASE / f"p{key}.dds")
        else:
            icon = Image.open(row).crop((0, 0, 24, 24))
            large = icon.resize((56, 56), Image.Resampling.LANCZOS)
            icon.resize((22, 22), Image.Resampling.LANCZOS).save(BASE / f"p{key}.dds")
        x, y = 12 + 396*(i//8), 4 + 64*(i%8)
        sheet.paste(large, (x, y), large)
        sheet.paste(icon, (x+76, y+16), icon)
        draw.text((x+120, y+27), LABELS[i], font=font, anchor="lm")
    draw.line((10,519,782,519), "#b39b60", 2)
    lands = "Пруссия|Бавария|Саксония|Вюртемберг|Баден|Гессен|Вольные города|Эльзас-Лотарингия|Мекленбург-Шверин|Брауншвейг|Герцогства|Транзитные земли|Малые дворы|Рейсс и Ангальт".split("|")
    for i, land in enumerate(lands):
        arms = Image.open(BASE / f"arms{i}.dds")
        arms.thumbnail((38,39), Image.Resampling.LANCZOS)
        x, y = 20 + 396*(i//7), 544 + 42*(i%7)
        sheet.paste(arms, (x, y-arms.height//2), arms)
        draw.text((x+58,y), land, font=font, anchor="lm")
    sheet.save("DESIGN/GERMANY_INSIGNIA.png")


if __name__ == "__main__":
    build()
