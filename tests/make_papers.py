"""Makes made-up papers in CBSE's layout for testing. The questions are invented, not copied."""
import io, pymupdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.utils import ImageReader, simpleSplit

Q38 = [
"The Civil Code of 1804 is linked with which ruler?", "Who started Young Italy?", "The silk routes carried which goods westward?",
"Who printed the Ninety Five Theses?", "Why was smallpox a powerful weapon in the conquest of America?",
("Explain the role of Cavour in the unification of Italy.", "Explain why Dalits stayed away from Civil Disobedience."),
("How did the Salt March begin the Civil Disobedience Movement? Explain in detail.", "Describe the Treaty of Vienna of 1815 and its aims."),
"CASE The Rowlatt Act was passed in 1919 and allowed detention of political prisoners without trial.",
"Two places A and B are marked on the given outline map of India. Identify them: A. Congress session of 1927 B. Indigo planters movement",
"Which soil is also called regur?", "Which crop is grown in the zaid season?", "Placer deposits are found in which places?",
"Project Tiger was launched for what purpose?", "Which dam is built on the Narmada: Sardar Sarovar or Tehri?", "Which city is the electronic capital of India?",
"Explain any two features of primitive subsistence farming.",
("Why is coal an important conventional source of energy? Give five points.", "Suggest five measures to control soil erosion in hilly areas."),
"CASE The village saved rainwater in tankas, and rooftop rainwater harvesting gave palar pani through the summer.",
"On the same outline map of India locate and label any three: a. Tarapur plant b. Kochi seaport c. Bhilai iron and steel plant",
"Which city is the headquarters of the European Union in Belgium?", "Majoritarianism in Sri Lanka favoured which group?", "Residuary subjects are handled by whom?",
"Which term describes politics based on religion: communalism or federalism?", "State two key features of federalism.", "How does the right to information make government transparent?",
"Explain three ways in which caste influences politics in India.",
("Describe five functions of political parties in a democracy.", "Explain how the 1992 amendment strengthened the gram panchayat and local government."),
"CASE Women in India face discrimination and the sexual division of labour at home and at work in many families.",
"Average income is also called what?", "Literacy rate measures which group of people?", "Which sector covers farming: the primary sector or tertiary sector?",
"Who issues currency notes in India?", "What is an asset used as a guarantee for a loan called: collateral or deposit?", "Investment made by MNCs is called what?",
"Explain how MGNREGA helps to reduce underemployment in villages.", "Why do Self Help Groups help rural women get loans without collateral?",
"How has rapid improvement in technology helped globalisation? Give three points.",
("Compare the organised and unorganised sectors on five points.", "Why should formal sector loans expand in rural areas? Give five reasons."),
]
M38 = {5:2,9:2,16:2,24:2,25:2,6:3,19:3,26:3,35:3,36:3,37:3,8:4,18:4,28:4,7:5,17:5,27:5,38:5}

def paper(hindi=True, vi_note=True):
    pdfmetrics.registerFont
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=A4); W, H = A4
    st = {"y": H - 70, "p": 1}
    def foot():
        c.setFont("Helvetica", 9); c.drawCentredString(W/2, 25, str(st["p"])); c.drawString(50, 25, "32/1/1"); c.drawRightString(W-40, 25, "P.T.O.")
        c.showPage(); st["y"] = H - 70; st["p"] += 1
    def put(text, x=80, num=None, marks=None, w=400):
        parts = simpleSplit(text, "Helvetica", 11, w)
        for i, t in enumerate(parts):
            if st["y"] < 75: foot()
            c.setFont("Helvetica", 11)
            if i == 0 and num: c.drawString(50, st["y"], num)
            c.drawString(x, st["y"], t)
            if i == len(parts) - 1 and marks: c.drawString(545, st["y"], str(marks))
            st["y"] -= 16
    put("SOCIAL SCIENCE", 230); put("General Instructions:", 50)
    for i, t in enumerate(["There are 38 questions in the question paper and all questions are compulsory.", "The paper has four sections.",
        "Very short answer questions carry 2 marks each.", "Short answer questions carry 3 marks each.", "Long answer questions carry 5 marks each."], 1):
        put(t, num=f"{i}.")
    names = {1: "SECTION A", 10: "SECTION B", 20: "SECTION C", 29: "SECTION D"}
    for n, q in enumerate(Q38, 1):
        if n in names: put(names[n], 250); put("(20 marks)", 250)
        if hindi and n % 3 == 0: put("çuEu esa ls dkSu&lk dFku lgh gS \\ fodYi pqfu,A", num=None)
        m = M38.get(n, 1)
        if isinstance(q, tuple):
            put("(A) " + q[0], num=f"{n}.", marks=m); put("OR", 280); put("(B) " + q[1], marks=m)
        elif q.startswith("CASE"):
            put("Read the source given below and answer the questions that follow.", num=f"{n}."); put(q[5:])
            for k, mk in ((1, 1), (2, 1), (3, 2)): put(f"{n}.{k} What does the source tell us about this, part {k}?", marks=mk)
        else:
            put(q, num=f"{n}.", marks=m)
            if m == 1:
                for o in "ABCD": put(f"({o}) Choice {o.lower()}", 100)
            if vi_note and n == 9: put("Note: The following question is for visually impaired candidates in lieu of Q. No. 9. Name the capital of France.")
    foot(); c.save(); return buf.getvalue()

def scan(pdf, pages=None):
    src = pymupdf.open(stream=pdf, filetype="pdf"); out = pymupdf.open()
    for p in src:
        pix = p.get_pixmap(dpi=150); n = out.new_page(width=p.rect.width, height=p.rect.height)
        n.insert_image(n.rect, stream=pix.tobytes("jpeg"))
    return out.tobytes()
