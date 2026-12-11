"""Hindi (05), Gujarati (06) and Sanskrit (07) test papers.

dec15p205.pdf  Hindi, good Unicode text layer, numbers "प्रश्न १.", options (क)(ख)(ग)(घ) on one line
jun16p205.pdf  Hindi, SHAPED text whose ligatures have no Unicode mapping (extracts as "Ēȱ", "कʏ")
dec16p205.pdf  Hindi, legacy-font simulation: visible Devanagari image + invisible Latin garbage text layer
dec15p206.pdf  Gujarati, numbers "૧.", options (અ)(બ)(ક)(ડ) one per line
dec15p207.pdf  Sanskrit, SCANNED (image only), options (अ)(ब)(स)(द)
keys use Devanagari / Gujarati digits and letters; 05 syllabus uses "इकाई-१" headings.
"""
import os

from fontpaths import DEVA, GUJ          # Noto on Linux, Nirmala UI / Mangal / Shruti on Windows
DIG_D = str.maketrans("0123456789", "०१२३४५६७८९")
DIG_G = str.maketrans("0123456789", "૦૧૨૩૪૫૬૭૮૯")

HINDI = [("भारत की राजधानी क्या है?", ["दिल्ली", "मुंबई", "कोलकाता", "चेन्नई"]),
         ("रामचरितमानस के रचयिता कौन हैं?", ["तुलसीदास", "सूरदास", "कबीर", "मीराबाई"]),
         ("गोदान उपन्यास किसने लिखा?", ["प्रेमचंद", "निराला", "प्रसाद", "महादेवी"]),
         ("कामायनी किस विधा की रचना है?", ["महाकाव्य", "नाटक", "उपन्यास", "कहानी"]),
         ("हिंदी की लिपि कौन सी है?", ["देवनागरी", "रोमन", "गुरुमुखी", "ब्राह्मी"]),
         ("छायावाद के प्रमुख कवि कौन हैं?", ["जयशंकर प्रसाद", "भारतेंदु", "बिहारी", "केशव"])]
GUJARATI = [("ગુજરાતનું પાટનગર કયું છે?", ["ગાંધીનગર", "અમદાવાદ", "સુરત", "વડોદરા"]),
            ("નરસિંહ મહેતા કયા યુગના કવિ છે?", ["મધ્યકાળ", "અર્વાચીન", "આધુનિક", "અનુઆધુનિક"]),
            ("સરસ્વતીચંદ્ર નવલકથાના લેખક કોણ છે?", ["ગોવર્ધનરામ", "મેઘાણી", "મુનશી", "પન્નાલાલ"]),
            ("ગુજરાતી ભાષાની લિપિ કઈ છે?", ["ગુજરાતી", "દેવનાગરી", "રોમન", "બ્રાહ્મી"]),
            ("મેઘાણીને કયું બિરુદ મળ્યું?", ["રાષ્ટ્રીય શાયર", "કવિ સમ્રાટ", "યુગ પુરુષ", "આદિ કવિ"])]
SANSKRIT = [("रघुवंशम् महाकाव्यस्य रचयिता कः?", ["कालिदासः", "भारविः", "माघः", "श्रीहर्षः"]),
            ("अष्टाध्यायी ग्रन्थस्य कर्ता कः?", ["पाणिनिः", "पतञ्जलिः", "कात्यायनः", "भर्तृहरिः"]),
            ("रामायणस्य रचयिता कः?", ["वाल्मीकिः", "व्यासः", "कालिदासः", "बाणः"]),
            ("मेघदूतम् किं काव्यम् अस्ति?", ["खण्डकाव्यम्", "महाकाव्यम्", "नाटकम्", "गद्यम्"])]
ANS_HI = "ABACAB"
ANS_GU = "ABCDA"
ANS_SA = "ABCD"


def _font_pdf(path, pages):
    """pages: list of list of (text, font) lines; unshaped insert_text keeps an exact Unicode text layer."""
    import fitz
    doc = fitz.open()
    for lines in pages:
        pg = doc.new_page()
        y = 60
        for text, font in lines:
            if font:
                pg.insert_text((50, y), text, fontsize=11, fontname="F" + os.path.basename(font)[8:12],
                               fontfile=font)
            else:
                pg.insert_text((50, y), text, fontsize=11)
            y += 17
    doc.save(str(path))
    doc.close()


def _shaped_page(doc, html):
    """Properly shaped Devanagari/Gujarati (HarfBuzz) - looks right, but ligatures lose their Unicode."""
    import fitz
    pg = doc.new_page()
    arch = fitz.Archive()
    arch.add(DEVA, "deva" + os.path.splitext(DEVA)[1])
    arch.add(GUJ, "guj" + os.path.splitext(GUJ)[1])
    css = ("@font-face {font-family: deva; src: url(deva" + os.path.splitext(DEVA)[1] + ");} "
           "@font-face {font-family: guj; src: url(guj" + os.path.splitext(GUJ)[1] + ");} "
           "body {font-family: deva, guj, sans-serif; font-size: 12pt; line-height: 1.5;}")
    pg.insert_htmlbox(fitz.Rect(50, 40, 560, 800), html, css=css, archive=arch)
    return pg


def _head(session, subj, roman):
    return [f"GUJARAT STATE ELIGIBILITY TEST {session.upper()}", subj, f"PAPER-{roman}", "Question Booklet"]


def _html_paper(session, subj, items, letters, prefix=""):
    h = "".join(f"<div>{x}</div>" for x in _head(session, subj, "II"))
    for n, (q, o) in enumerate(items, 1):
        h += f"<div>{prefix}{str(n).translate(DIG_D)}. {q}</div>"
        h += "".join(f"<div>({letters[i]}) {o[i]}</div>" for i in range(4))
    return h


def hindi_good(path):
    lines = [(x, None) for x in _head("December 2015", "HINDI", "II")]
    for n, (q, o) in enumerate(HINDI, 1):
        lines.append((f"प्रश्न {str(n).translate(DIG_D)}. {q}", DEVA))
        lines.append(("  ".join(f"({'कखगघ'[i]}) {o[i]}" for i in range(4)), DEVA))
    _font_pdf(path, [lines])


def hindi_broken(path):
    import fitz
    doc = fitz.open()
    _shaped_page(doc, _html_paper("June 2016", "HINDI", HINDI, "कखगघ"))
    doc.save(str(path))
    doc.close()


def _raster(src_doc, out_path, garbage_layer=None):
    import fitz
    out = fitz.open()
    for p in src_doc:
        pix = p.get_pixmap(dpi=300)
        np_ = out.new_page(width=p.rect.width, height=p.rect.height)
        np_.insert_image(np_.rect, stream=pix.tobytes("png"))
        if garbage_layer:
            y = 60
            for ln in garbage_layer:
                np_.insert_text((50, y), ln, fontsize=11, render_mode=3)     # invisible text layer
                y += 17
    out.save(str(out_path))
    out.close()


def hindi_legacy(path):
    import fitz
    doc = fitz.open()
    _shaped_page(doc, _html_paper("December 2016", "HINDI", HINDI, "कखगघ"))
    # what a Kruti Dev PDF's text layer looks like: Latin letters standing for Devanagari glyphs
    garbage = ["GUJARAT STATE ELIGIBILITY TEST DECEMBER 2016", "HINDI", "PAPER-II"] + \
        [f"{n}. Hkkjr dh jkt/kkuh D;k gS\\" for n in range(1, 7)] + ["(d) fnYyh ([k) eqacbZ (x) dksydkrk (?k) psUubZ"]
    _raster(doc, path, garbage)
    doc.close()


def gujarati_good(path):
    lines = [(x, None) for x in _head("December 2015", "GUJARATI", "II")]
    for n, (q, o) in enumerate(GUJARATI, 1):
        lines.append((f"{str(n).translate(DIG_G)}. {q}", GUJ))
        for i in range(4):
            lines.append((f"({'અબકડ'[i]}) {o[i]}", GUJ))
    _font_pdf(path, [lines])


def sanskrit_scanned(path):
    import fitz
    doc = fitz.open()
    _shaped_page(doc, _html_paper("December 2015", "SANSKRIT", SANSKRIT, "अबसद"))
    _raster(doc, path)
    doc.close()


def key(path, session, subj, answers, letters, digits):
    lines = [(f"GUJARAT STATE ELIGIBILITY TEST {session.upper()}", None), (f"{subj} PAPER-II", None),
             ("FINAL ANSWER KEY", None)]
    font = GUJ if digits == DIG_G else DEVA
    lines += [(f"{str(i).translate(digits)}  {letters['ABCD'.index(a)]}", font) for i, a in enumerate(answers, 1)]
    _font_pdf(path, [lines])


def syllabus(path):
    _font_pdf(path, [[("GSET HINDI (05) SYLLABUS", None),
                      ("इकाई-१ आदिकाल और भक्तिकाल", DEVA), ("कबीर तुलसीदास सूरदास मीराबाई रामचरितमानस भक्ति", DEVA),
                      ("इकाई-२ आधुनिक कविता", DEVA), ("छायावाद जयशंकर प्रसाद कामायनी महाकाव्य निराला महादेवी", DEVA),
                      ("इकाई-३ गद्य साहित्य", DEVA), ("प्रेमचंद गोदान उपन्यास कहानी नाटक", DEVA),
                      ("इकाई-४ भाषा", DEVA), ("देवनागरी लिपि हिंदी भाषा का विकास राजधानी", DEVA),
                      # V1.14.10: a syllabus is trusted for automatic mapping only with >= 5 units
                      ("इकाई-५ लोक साहित्य", DEVA), ("लोकगीत लोककथा लोकनाट्य पहेली कहावत", DEVA)]])


def build(folder):
    os.makedirs(folder, exist_ok=True)
    j = lambda n: os.path.join(folder, n)
    hindi_good(j("dec15p205.pdf"))
    key(j("dec15p205 (1).pdf"), "December 2015", "HINDI", ANS_HI, "कखगघ", DIG_D)
    hindi_broken(j("jun16p205.pdf"))
    key(j("jun16p205 (1).pdf"), "June 2016", "HINDI", ANS_HI, "कखगघ", DIG_D)
    hindi_legacy(j("dec16p205.pdf"))
    key(j("dec16p205 (1).pdf"), "December 2016", "HINDI", ANS_HI, "कखगघ", DIG_D)
    gujarati_good(j("dec15p206.pdf"))
    key(j("dec15p206 (1).pdf"), "December 2015", "GUJARATI", ANS_GU, "અબકડ", DIG_G)
    sanskrit_scanned(j("dec15p207.pdf"))
    key(j("dec15p207 (1).pdf"), "December 2015", "SANSKRIT", ANS_SA, "अबसद", DIG_D)
    syllabus(j("05 syllabus.pdf"))
    return sorted(os.listdir(folder))
