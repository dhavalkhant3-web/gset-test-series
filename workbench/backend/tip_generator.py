"""
Question-wise Tip / Hint generator for the GSET Workbench (V1.9.3).

Rules this module enforces in code:
  * The generator never receives the official answer, the extracted answer or the answer status:
    `generate_tip()` drops those keys before looking at the question, so a tip can never be
    derived from (or reveal) the answer key.
  * Tips are built only from evidence that is actually present: the question text, its options,
    whether a figure is on the source page, and the syllabus unit (official, or a provisional
    suggestion clearly labelled as such). Formulas come only from the curated FORMULAS table of
    standard textbook relations; nothing is invented.
  * A tip never contains the full text of any option, so it cannot point at one option.
  * Incomplete, unreadable, low-confidence OCR, very short or figure-dependent questions get
    tip_status REVIEW_REQUIRED and either no tip or a clearly marked preliminary hint.
  * A generated tip is a DRAFT. Only a human can make it APPROVED. Tips never affect
    question verification.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Optional

TIP_GENERATOR_VERSION = "1.1"   # 1.1: Hindi / Sanskrit / Gujarati tips

DRAFT, REVIEW_REQUIRED, APPROVED, NOT_GENERATED = "DRAFT", "REVIEW_REQUIRED", "APPROVED", "NOT_GENERATED"
TIP_STATUSES = (DRAFT, REVIEW_REQUIRED, APPROVED, NOT_GENERATED)
PRELIMINARY = "PRELIMINARY (verify against the source page): "
OCR_MIN_CONF = 70.0
_ANSWER_KEYS = ("official_answer", "extracted_answer", "answer_status", "answer_source_file",
                "answer_source_page", "approved")

# ------------------------------------------------------------------ curated standard relations
# (pattern on question+options text, relation). Standard textbook formulas only; each one is a
# method/relation, never a fact that is itself the answer to a counting question.
FORMULAS = [
    (r"hardy|weinberg|allele frequenc|gene frequenc|genotype frequenc|carrier frequenc",
     "Hardy-Weinberg: p + q = 1 and p² + 2pq + q² = 1; if the recessive phenotype frequency is "
     "given, it equals q², so start by taking its square root."),
    (r"recombina\w* frequenc|map distance|map unit|centimorgan|\bcm\b.*(gene|map)|recombinant",
     "Recombination frequency (%) = (recombinant progeny ÷ total progeny) × 100; "
     "1% recombination = 1 map unit (cM)."),
    (r"lineweaver|double[- ]reciprocal",
     "Lineweaver-Burk: 1/v = (Km/Vmax)(1/[S]) + 1/Vmax; y-intercept = 1/Vmax, x-intercept = −1/Km, "
     "slope = Km/Vmax."),
    (r"michaelis|\bkm\b|\bvmax\b|v max",
     "Michaelis-Menten: v = Vmax[S] / (Km + [S]); at [S] = Km the velocity is Vmax/2."),
    (r"henderson|hasselbalch|\bpka\b",
     "Henderson-Hasselbalch: pH = pKa + log([A⁻]/[HA])."),
    (r"\bph\b.*(\[h|hydrogen ion|h\+ concentration|molar)|(\[h|hydrogen ion conc).*\bph\b",
     "pH = −log₁₀[H⁺]."),
    (r"gibbs|free energy|Δg|delta ?g\b",
     "ΔG = ΔH − TΔS and ΔG°′ = −RT ln K′eq; "
     "a process is spontaneous when ΔG < 0."),
    (r"nernst|equilibrium potential",
     "Nernst: E = (RT/zF) ln([ion]out/[ion]in), about (61.5/z) log₁₀([out]/[in]) mV at 37 °C."),
    (r"beer|lambert|absorbance|molar absorptivity|extinction coefficient",
     "Beer-Lambert: A = ε × c × l (absorbance = molar absorption coefficient × "
     "concentration × path length)."),
    (r"generation time|doubling time|number of generations|bacterial growth",
     "Exponential growth of cells: N = N₀ × 2ⁿ, n = (log N − log N₀)/log 2, "
     "generation time g = t/n."),
    (r"logistic|carrying capacity",
     "Logistic growth: dN/dt = rN(K − N)/K."),
    (r"exponential growth|intrinsic rate of (natural )?increase",
     "Exponential growth: dN/dt = rN, so Nₜ = N₀e^(rt)."),
    (r"mark[- ]recapture|capture[- ]recapture|lincoln|petersen",
     "Lincoln-Petersen: N = (M × C)/R (marked in first sample × caught in second sample "
     "÷ marked animals recaptured)."),
    (r"shannon",
     "Shannon index: H′ = −Σ pᵢ ln pᵢ, where pᵢ is the proportion of species i."),
    (r"simpson",
     "Simpson's index: D = Σ n(n − 1) / [N(N − 1)]; diversity is often reported as 1 − D."),
    (r"\bq10\b|q₁₀|temperature coefficient",
     "Q₁₀ = (R₂/R₁)^(10/(T₂ − T₁))."),
    (r"chargaff|base composition|(per ?cent|%)\s*(of\s*)?(adenine|guanine|cytosine|thymine)",
     "Chargaff's rule for double-stranded DNA: A = T and G = C, so %A + %G = 50%."),
    (r"dihybrid|monohybrid|trihybrid|test ?cross|phenotypic ratio|genotypic ratio",
     "Treat each gene separately (Punnett square or product rule), then multiply the independent "
     "probabilities to get the combined ratio."),
    (r"probability.*(child|offspring|progeny|son|daughter)|(child|offspring|progeny).*probability",
     "Use the product rule for independent events (multiply) and the sum rule for mutually exclusive "
     "outcomes (add)."),
    (r"magnification",
     "Magnification = image size ÷ actual size (keep both in the same unit)."),
    (r"resolving power|resolution limit|limit of resolution|numerical aperture",
     "Resolution limit d = 0.61λ / NA (smaller d = better resolution)."),
    (r"water potential|solute potential|pressure potential|osmotic potential",
     "Ψw = Ψs + Ψp; water moves from higher (less negative) to lower water potential."),
    (r"cardiac output|stroke volume",
     "Cardiac output = stroke volume × heart rate."),
    (r"dilution|stock solution|molarity|\bmolar\b|millimolar",
     "C₁V₁ = C₂V₂; moles = molarity × volume in litres."),
    (r"gross primary|net primary|\bnpp\b|\bgpp\b",
     "Net primary productivity = gross primary productivity − respiration (NPP = GPP − R)."),
    (r"respiratory quotient|\brq\b",
     "Respiratory quotient RQ = volume of CO₂ released ÷ volume of O₂ consumed."),
    (r"\bpcr\b.*cycle|cycles? of (pcr|amplification)",
     "Ideal PCR amplification: copies after n cycles = starting copies × 2ⁿ."),
]
_FORMULAS = [(re.compile(p, re.I), f) for p, f in FORMULAS]

_STOP = set("""a about above after again all also among an and any are as at be because been before being below
between both but by can could did do does each either few for from further had has have having he her here his how
however i if in into is it its itself just least less many may more most much must neither no nor not of off on
once one only or other our out over own per same she should so some such than that the their them then there these
they this those through thus to too two under until up upon very was we were what when where whether which while
who whom whose why will with within without would you your following given correct incorrect statement statements
option options answer choose select true false regarding respect related refers referred known called term terms
type types example examples among belong belongs belonging found shown above below question questions code codes
list column match matching pair pairs assertion reason both neither either none best most least generally usually
mainly only also number numbers first second third fourth find value values used use uses using called characteristic
characteristics feature features process processes part parts""".split())
_BIO_SUFFIX = re.compile(r"(ase|ases|osis|esis|ysis|asis|ism|isms|cyte|cytes|plast|plasts|some|somes|gen|gens|"
                         r"ine|ines|ose|oses|ide|ides|phyte|phytes|zoa|blast|blasts|ogen|in|ins|ion|ions|"
                         r"ology|cycle|phase|plasm|cell|cells|tion)$", re.I)
_ENZYME = re.compile(r"\w+ases?$", re.I)
_PROCESS = re.compile(r"\w+(osis|esis|ysis|asis)$|^(photo)?respiration$|^transcription$|^translation$|"
                      r"^replication$|^fermentation$|^fertili[sz]ation$|^pollination$|^transpiration$|"
                      r"^excretion$|^digestion$|^absorption$|^ovulation$|^mutation$|^(de)?nitrification$|"
                      r"^ammonification$|^germination$|^differentiation$|^transduction$|^transformation$|"
                      r"^conjugation$|^recombination$|^(photo|oxidative )?phosphorylation$|^oxidation$|"
                      r"^secretion$|^filtration$|^reabsorption$|^coagulation$|^regeneration$|^speciation$|"
                      r"^adaptation$|^evolution$|^selection$|^fixation$|^imbibition$|^vernali[sz]ation$|^cycle$", re.I)
_STRUCTURE = re.compile(r"\w+(cyte|cytes|plast|plasts|some|somes|plasm|cell|cells|blast|blasts)$", re.I)

_FIGURE_REF = re.compile(r"\b(figure|fig\.|diagram|graph|plot|curve|picture|image|drawing|labell?ed|shown below|"
                         r"given below figure|structure shown|in the figure|following figure)\b", re.I)
_ASSERTION = re.compile(r"\bassertion\b.*\breason\b|\(a\).*\(r\)|\bstatement[- ]?i\b.*\bstatement[- ]?ii\b",
                        re.I | re.S)
_STATEMENTS = re.compile(r"\bstatements?\b|\bwhich of the (above|following) (is|are) (true|correct|false|incorrect)",
                         re.I)
_MATCH = re.compile(r"\bmatch\b|\blist[- ]?(i|1)\b|\bcolumn[- ]?(i|1|a)\b", re.I)
_SEQUENCE = re.compile(r"\b(correct|proper|right|chronological)\s+(order|sequence)\b|\barrange\b|\bsequence of\b",
                       re.I)
_NEGATIVE = re.compile(r"\b(not|incorrect|false|except|wrong|untrue|cannot|never)\b", re.I)
_NUMERIC_ASK = re.compile(r"\b(calculate|compute|estimate|how many|how much|what (is|will be) the (value|number|"
                          r"probability|frequency|ratio|percentage|concentration|rate|amount))\b|\bratio\b|"
                          r"\bpercentage\b|\bprobability\b", re.I)
_COMBO_OPT = re.compile(r"^\s*(\(?[a-d1-4ivx]+\)?\s*(,|and|&|only)\s*)+\(?[a-d1-4ivx]*\)?\s*(only)?\s*$|"
                        r"^\s*\(?[a-d1-4ivx]+\)?\s*only\s*$|^\s*(both|all|none)\b", re.I)
_NUM_OPT = re.compile(r"^\s*[-+−]?\d[\d.,:/\s]*\s*[%a-zA-Zµ°/]{0,8}\s*$")


def _norm(s: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def _readability(text: str) -> float:
    chars = [ch for ch in text if not ch.isspace()]
    if not chars:
        return 0.0
    good = sum(ch.isalnum() or ch in ".,;:()[]-+/%'\"?=<>°µ→" for ch in chars)
    return good / len(chars)


def _words(text: str) -> list:
    return re.findall(r"[A-Za-z][A-Za-z\-]{2,}", text)


_GENERIC = set("""showing show shows shown identify identified required require requires originated believed present
presence involved observed occur occurs occurring produced produce produces known give gives stage stages during
contain contains containing consider considered choose refer refers based mainly cause caused causes result results
formed form forms play plays role important major help helps list list-i list-ii list-iii list-iv i ii iii iv
category group groups level levels state states specific certain various different similar common particular
generally occurs following given respectively total main method methods takes take taking place part function
functions unwinds act acts acting""".split())


def _phrases(question: str) -> list:
    """Runs of up to three consecutive content words (e.g. 'Calvin cycle', 'Golgi apparatus')."""
    runs, cur = [], []
    for tok in re.findall(r"[A-Za-z][A-Za-z\-]*|[^A-Za-z\s]+", question):
        lw = tok.lower().strip("-")
        if re.match(r"[A-Za-z]", tok) and len(lw) >= 3 and lw not in _STOP and lw not in _GENERIC:
            cur.append(tok.strip("-"))
            if len(cur) == 3:
                runs.append(cur)
                cur = []
        else:
            if cur:
                runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return [" ".join(r) for r in runs]


def _key_terms(question: str, options: list, syllabus_text: str, limit: int = 3) -> list:
    """Distinctive terms/phrases of the question (never an option's full text), in question order."""
    opts = {o.lower() for o in options if o}
    syl = {w.lower() for w in _words(syllabus_text or "")}
    seen, scored = set(), []
    for i, ph in enumerate(_phrases(question)):
        lp = ph.lower()
        if lp in seen or lp in opts or (len(ph) < 4 and " " not in ph):
            continue
        seen.add(lp)
        words = lp.split()
        score = sum(min(len(w), 12) for w in words) / 4.0
        score += 2 * sum(bool(_BIO_SUFFIX.search(w)) for w in words)
        score += 2 * sum(w in syl for w in words)
        score += sum(1 for w in ph.split() if w[:1].isupper()) if i > 0 else 0
        scored.append((score, i, ph))
    best = sorted(scored, key=lambda x: (-x[0], x[1]))[:limit]
    return [w for _s, _i, w in sorted(best, key=lambda x: x[1])]


def _concept_prompt(terms: list, asks_enzyme: bool = False) -> str:
    """A recall prompt for the strongest biology term; no facts are asserted."""
    last = lambda t: t.split()[-1]
    for t in terms:
        if _ENZYME.match(last(t)):
            return f"identify the enzyme ({t}): recall the reaction it catalyses, its substrate and where it acts"
    if asks_enzyme:
        return "recall which enzyme acts at this step, its substrate and the reaction it catalyses"
    for t in terms:
        if _PROCESS.match(last(t)):
            return f"recall where {t} takes place, its key steps and what it produces or requires"
    for t in terms:
        if _STRUCTURE.match(last(t)):
            return f"recall the structure and function of the {t} and what distinguishes it from similar ones"
    if len(terms) >= 2:
        return "recall what each term means and how they are connected in this question"
    return f"recall the defining feature of {terms[0]}"


def input_hash(q: dict, syllabus_label: Optional[str], figure_on_page: bool) -> str:
    """Hash of every input the tip depends on (never the answer)."""
    keys = ("question", "option_a", "option_b", "option_c", "option_d", "incomplete", "extraction_method",
            "ocr_confidence")
    payload = {k: q.get(k) for k in keys}
    payload.update({"syllabus": syllabus_label, "figure": bool(figure_on_page), "v": TIP_GENERATOR_VERSION})
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[:32]


def _strip_option_text(tip: str, options: list) -> str:
    """Safety net: a tip must never quote a full option."""
    for o in sorted((o for o in options if o and len(o) >= 4), key=len, reverse=True):
        tip = re.sub(r"(?i)(?<!\w)" + re.escape(o) + r"(?!\w)", "one of the options", tip)
    return tip


# ----------------------------------------------------------------------------- Hindi / Gujarati tips
_DEVA = re.compile(r"[\u0900-\u097F]")
_GUJR = re.compile(r"[\u0A80-\u0AFF]")
_IND_WORD = re.compile(r"[\u0900-\u097F]{3,}|[\u0A80-\u0AFF]{3,}")
_BROKEN = re.compile(r"(?<=[\u0900-\u097F\u0A80-\u0AFF])[\u00A1-\u02FF]|[\u00A1-\u02FF](?=[\u0900-\u097F\u0A80-\u0AFF])")
_IND_STOP = set("""क्या कौन कौनसा कौनसी किस किसने किसको किसका किसकी किसके किसे कहाँ कब कैसे क्यों है हैं था थी थे
के की का में से को और तथा एवं यह वह ये वे इस उस इन उन निम्नलिखित निम्न लिखित सही गलत नहीं कथन विकल्प
प्रश्न किया गया गई लिखा लिखी होता होती होते हुआ हुई जाता जाती जाते रूप द्वारा लिए साथ बाद पहले अथवा या
कः का किम् अस्ति भवति सन्ति कस्य कस्मिन् केन कुत्र इति एव अपि च वा न
શું કયું કયા કયો કઈ કોણ કોણે કોને કેમ ક્યારે ક્યાં છે હતું હતા હતી ના ની નું નો નાં માં થી ને અને તથા
આ તે એ નીચેનામાંથી નીચેના નીચે સાચું ખોટું વિધાન વિકલ્પ પ્રશ્ન લખ્યું લખી લખેલ થાય થયો થઈ દ્વારા માટે
સાથે પછી પહેલાં અથવા કે
कीजिए कीजिये चुनिए बताइए दीजिए लिखिए सूची सूचियों विकल्पों कूट नीचे दिए दिया उत्तर
કરો યાદી પસંદ આપેલ આપેલા ઉત્તર જવાબ સંકેત""".split())
_IND_RX = {
    "assertion": re.compile(r"अभिकथन|कथन\s*\(?A\)?.*कारण|विधान\s*\(?A\)?.*કારણ|વિધાન.*કારણ"),
    "match": re.compile(r"सुमेलित|सुमेल|मिलान|मिलाइए|मिलाएँ|સુમેળ|જોડકાં|જોડો|જોડ\s|યોગ્ય\s*જોડ|सूची\s*-?\s*I|યાદી\s*-?\s*I"),
    "sequence": re.compile(r"कालक्रम|क्रम\s*में|सही\s*क्रम|ક્રમ|કાલક્રમ"),
    "statements": re.compile(r"कथनों|कथन\s*[I1१]|વિધાનો|વિધાન\s*[I1૧]"),
    "negative": re.compile(r"नहीं\s*है|असत्य|गलत|सुमेलित\s*नहीं|ખોટું|ખોટી|ખોટો|નથી|અસત્ય|न\s+अस्ति"),
    "author": re.compile(r"रचयिता|रचनाकार|लेखक|किसने\s*लिख|कर्ता|कविः|કર્તા|લેખક|કોણે\s*લખ|કવિ\s"),
    "figure": re.compile(r"चित्र|आरेख|ग्राफ|આકૃતિ|ચિત્ર|આલેખ"),
}
_IND_TEXT = {
    "hi": {"assertion": "अभिकथन (A) और कारण (R) को पहले अलग-अलग सही/गलत जाँचें; दोनों सही हों तभी देखें कि R, A की सही व्याख्या करता है या नहीं।",
           "match": "जिन जोड़ों के बारे में आप पक्के हैं उन्हें पहले मिलाएँ, फिर उनसे टकराने वाले विकल्प हटा दें; एक-दो पक्के जोड़े अक्सर एक ही विकल्प छोड़ते हैं।",
           "sequence": "पहला और अंतिम चरण जो पक्का हो उसे तय करें, फिर बाकी क्रम लगाएँ; असंभव क्रम वाले विकल्प हटाएँ।",
           "statements": "हर कथन को अलग से सही/गलत जाँचें, फिर विकल्प देखें; जिस विकल्प में गलत कथन हो उसे हटाएँ।",
           "negative": "ध्यान दें: प्रश्न अपवाद (नहीं / गलत) पूछ रहा है — हर विकल्प को जाँचें और जो मेल न खाए उसे चुनें।",
           "author": "रचना और रचनाकार का संबंध याद करें: रचना किस काल, युग या विधा की है — इससे विकल्प छाँटें।",
           "figure": "पहले चित्र/आरेख को ध्यान से देखें: उसके नाम, अंक या तीर पहचानें, फिर विकल्प पढ़ें।",
           "terms": "मुख्य संकेत: {t} — इन शब्दों का अर्थ और आपसी संबंध याद करें।",
           "syl": "पाठ्यक्रम क्षेत्र: {u}।", "syl_p": "संभावित पाठ्यक्रम क्षेत्र (अस्थायी): {u}।",
           "pre": "प्रारंभिक (मूल पृष्ठ से मिलाएँ): "},
    "gu": {"assertion": "વિધાન (A) અને કારણ (R) ને પહેલા અલગ-અલગ સાચું/ખોટું ચકાસો; બંને સાચાં હોય તો જ જુઓ કે R, A ની સાચી સમજૂતી છે કે નહીં.",
           "match": "જે જોડ વિશે તમને પાકી ખાતરી હોય તે પહેલા જોડો, પછી તેની સાથે ન બેસતા વિકલ્પો દૂર કરો; એક-બે પાકી જોડ ઘણીવાર એક જ વિકલ્પ બાકી રાખે છે.",
           "sequence": "પહેલું અને છેલ્લું પગલું જે પાકું હોય તે નક્કી કરો, પછી બાકીનો ક્રમ ગોઠવો; અશક્ય ક્રમવાળા વિકલ્પો દૂર કરો.",
           "statements": "દરેક વિધાનને અલગથી સાચું/ખોટું ચકાસો, પછી વિકલ્પો જુઓ; ખોટું વિધાન ધરાવતો વિકલ્પ દૂર કરો.",
           "negative": "ધ્યાન આપો: પ્રશ્ન અપવાદ (ખોટું / નથી) પૂછે છે — દરેક વિકલ્પ ચકાસો અને જે બંધ ન બેસે તે શોધો.",
           "author": "કૃતિ અને કર્તાનો સંબંધ યાદ કરો: કૃતિ કયા યુગ કે સ્વરૂપની છે તે પરથી વિકલ્પો ગાળો.",
           "figure": "પહેલા આકૃતિ ધ્યાનથી જુઓ: તેના નામ, આંકડા કે તીર ઓળખો, પછી વિકલ્પો વાંચો.",
           "terms": "મુખ્ય સંકેત: {t} — આ શબ્દોનો અર્થ અને પરસ્પર સંબંધ યાદ કરો.",
           "syl": "અભ્યાસક્રમ વિભાગ: {u}.", "syl_p": "સંભવિત અભ્યાસક્રમ વિભાગ (કામચલાઉ): {u}.",
           "pre": "પ્રાથમિક (મૂળ પાના સાથે સરખાવો): "},
}


def _indic_lang(text: str) -> Optional[str]:
    d, g, l = len(_DEVA.findall(text)), len(_GUJR.findall(text)), len(re.findall(r"[A-Za-z]", text))
    if g >= 5 and g >= d and g > l:
        return "gu"
    if d >= 5 and d > g and d > l:
        return "hi"
    return None


def _indic_terms(text: str, options: list) -> list:
    opt = " ".join(options)
    out = []
    for w in _IND_WORD.findall(text):
        w = w.strip("।॥.,;:?!")
        if len(w) < 3 or w in _IND_STOP or w in out or w in opt:
            continue
        out.append(w)
    return out[:3]


def _indic_tip(q, text, options, lang, syllabus_label, syllabus_is_official, figure_on_page) -> dict:
    T = _IND_TEXT[lang]
    reasons = []
    if len(text) < 12 or len(text.split()) < 3:
        reasons.append("question text too short to interpret reliably")
    if q.get("incomplete") or any(not o for o in options):
        reasons.append("question or options incomplete")
    if (q.get("extraction_method") == "OCR" and
            (q.get("ocr_confidence") is None or float(q.get("ocr_confidence")) < OCR_MIN_CONF)):
        reasons.append("OCR text with low or unknown confidence")
    if "�" in text or _BROKEN.search(text):
        reasons.append("text contains unreadable or corrupted characters")
    parts, sources = [], []
    kinds = [k for k in ("assertion", "match", "sequence", "statements") if _IND_RX[k].search(text)][:1]
    if _IND_RX["negative"].search(text) and "assertion" not in kinds:
        kinds.append("negative")
    if _IND_RX["author"].search(text):
        kinds.append("author")
    if _IND_RX["figure"].search(text):
        kinds.append("figure")
        reasons.append("question depends on a figure that was not machine-checked" if figure_on_page else
                       "question refers to a figure but no image was found on the source page")
    for k in kinds:
        parts.append(T[k])
        sources.append("figure_reference" if k == "figure" else "question_structure")
    terms = _indic_terms(text, options)
    if terms:
        parts.append(T["terms"].format(t=", ".join(f"'{t}'" for t in terms)))
        sources.append("question_content")
    if syllabus_label:
        parts.append((T["syl"] if syllabus_is_official else T["syl_p"]).format(u=syllabus_label))
        sources.append("syllabus")
    if not parts or sources == ["syllabus"]:
        reasons.append("no reliable clue found in the question text")
        return {"tip": "", "tip_status": REVIEW_REQUIRED, "tip_source": "insufficient_evidence",
                "tip_review_required": True, "tip_reasons": list(dict.fromkeys(reasons))}
    tip = _strip_option_text(" ".join(parts), options)
    source = "+".join(dict.fromkeys(sources)) + f"+lang_{lang}"
    if reasons:
        return {"tip": T["pre"] + tip, "tip_status": REVIEW_REQUIRED, "tip_source": source,
                "tip_review_required": True, "tip_reasons": list(dict.fromkeys(reasons))}
    return {"tip": tip, "tip_status": DRAFT, "tip_source": source, "tip_review_required": False, "tip_reasons": []}


def generate_tip(question: dict, syllabus_label: Optional[str] = None, syllabus_is_official: bool = False,
                 figure_on_page: bool = False, syllabus_text: str = "") -> dict:
    """Return {"tip", "tip_status", "tip_source", "tip_review_required", "tip_reasons"}.

    `question` is a questions-table row; answer fields are discarded before use."""
    q = {k: v for k, v in dict(question).items() if k not in _ANSWER_KEYS}
    text = _norm(q.get("question"))
    options = [_norm(q.get(f"option_{k}")) for k in "abcd"]
    reasons: list = []

    if not text:
        return {"tip": "", "tip_status": REVIEW_REQUIRED, "tip_source": "insufficient_evidence",
                "tip_review_required": True, "tip_reasons": ["question text is empty"]}
    lang = _indic_lang(text)
    if lang:          # V1.12: Hindi / Sanskrit / Gujarati question -> tip in the question's language
        return _indic_tip(q, text, options, lang, syllabus_label, syllabus_is_official, figure_on_page)
    if len(text) < 25 or len(_words(text)) < 4:
        reasons.append("question text too short to interpret reliably")
    if q.get("incomplete") or any(not o for o in options):
        reasons.append("question or options incomplete")
    if (q.get("extraction_method") == "OCR" and
            (q.get("ocr_confidence") is None or float(q.get("ocr_confidence")) < OCR_MIN_CONF)):
        reasons.append("OCR text with low or unknown confidence")
    if "�" in text or _readability(text) < 0.85:
        reasons.append("text contains unreadable or corrupted characters")
    figure_ref = bool(_FIGURE_REF.search(text))
    if figure_ref:
        reasons.append("question depends on a figure that was not machine-checked" if figure_on_page else
                       "question refers to a figure but no image was found on the source page")

    full = " ".join([text] + options)
    parts: list = []
    sources: list = []

    # 1 question structure
    if _ASSERTION.search(text):
        parts.append("Judge the Assertion (A) and the Reason (R) separately as true or false first; only if both "
                     "are true, check whether R correctly explains A.")
        sources.append("question_structure")
    elif _MATCH.search(text):
        parts.append("Match the pairs you are most certain of first, then eliminate every option that contradicts "
                     "them; one or two sure pairs often leave a single option.")
        sources.append("question_structure")
    elif _SEQUENCE.search(text):
        parts.append("Fix the first and last steps you are sure of, then place the rest; eliminate options "
                     "with an impossible order.")
        sources.append("question_structure")
    elif _STATEMENTS.search(text) or sum(bool(_COMBO_OPT.match(o)) for o in options) >= 3:
        parts.append("Evaluate each statement on its own as true or false before looking at the option "
                     "combinations; drop any option that contains a statement you know is wrong.")
        sources.append("question_structure")
    if _NEGATIVE.search(text) and not _ASSERTION.search(text):
        parts.append("Note the wording: the question asks for the exception (NOT / incorrect), so test each "
                     "option against the concept and look for the one that does not fit.")
        sources.append("question_structure")
    if figure_ref:
        parts.append("Study the figure first: read its labels, axes or arrows and identify what it shows "
                     "before reading the options.")
        sources.append("figure_reference")

    # 2 numerical: relation from the curated table, else the first calculation step
    formulas = [f for rx, f in _FORMULAS if rx.search(full)]
    numeric = bool(_NUMERIC_ASK.search(text)) or (sum(bool(_NUM_OPT.match(o)) for o in options if o) >= 3
                                                   and bool(re.search(r"\d", text)))
    if formulas:
        parts.append("Relevant relation: " + " ".join(formulas[:2]))
        sources.append("formula_reference")
    elif numeric:
        parts.append("Write down the given quantities with their units, identify what is asked, and choose the "
                     "relation that links them before calculating.")
        sources.append("question_structure")
    if sum(bool(_NUM_OPT.match(o)) for o in options if o) >= 3:
        parts.append("The options are numerical: estimate the order of magnitude first to rule some out.")

    # 3 concept clue from the question's own distinctive terms
    terms = _key_terms(text, options, syllabus_text)
    if terms:
        quoted = ", ".join(f"'{t}'" for t in terms)
        asks_enzyme = bool(re.search(r"\benzymes?\b", text, re.I))
        parts.append(f"Key clue: {quoted} - {_concept_prompt(terms, asks_enzyme)}.")
        sources.append("question_content")

    # 4 syllabus area (official unit, or a provisional suggestion labelled as such)
    if syllabus_label:
        parts.append(("Syllabus area: " if syllabus_is_official else "Likely syllabus area (provisional): ")
                     + syllabus_label + ".")
        sources.append("syllabus")

    if not parts or sources == ["syllabus"]:
        reasons.append("no reliable clue found in the question text")
        return {"tip": "", "tip_status": REVIEW_REQUIRED, "tip_source": "insufficient_evidence",
                "tip_review_required": True, "tip_reasons": list(dict.fromkeys(reasons))}

    tip = _strip_option_text(" ".join(parts), options)
    if len(tip) > 600:
        tip = tip[:597].rsplit(" ", 1)[0] + "..."
    source = "+".join(dict.fromkeys(sources))
    if reasons:
        return {"tip": PRELIMINARY + tip, "tip_status": REVIEW_REQUIRED, "tip_source": source,
                "tip_review_required": True, "tip_reasons": list(dict.fromkeys(reasons))}
    return {"tip": tip, "tip_status": DRAFT, "tip_source": source, "tip_review_required": False,
            "tip_reasons": []}
