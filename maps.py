"""Map work: places for each lesson, drawn as numbered points on an outline of India.

Class 10 places follow the map list in CBSE's 2026-27 syllabus PDF. The outline is Natural Earth's India
edition (public domain), simplified, which follows the boundaries used in Indian school maps.
"""
import json, math
from pathlib import Path

# chapters that show it | title | places as  name ; latitude ; longitude ; what to write
GROUPS = {10: """
H2,HM | Nationalism in India: Congress sessions and movements
Calcutta (Kolkata) ; 22.57 ; 88.36 ; Congress session, September 1920. West Bengal
Nagpur ; 21.15 ; 79.09 ; Congress session, December 1920. Maharashtra
Madras (Chennai) ; 13.08 ; 80.27 ; Congress session, 1927. Tamil Nadu
Champaran ; 26.65 ; 84.92 ; Movement of indigo planters, 1917. Bihar
Kheda ; 22.75 ; 72.68 ; Peasant satyagraha, 1917. Gujarat
Ahmedabad ; 23.02 ; 72.57 ; Cotton mill workers' satyagraha, 1918. Gujarat
Amritsar ; 31.63 ; 74.87 ; Jallianwala Bagh incident, 1919. Punjab
Dandi ; 20.89 ; 72.80 ; Salt March, start of Civil Disobedience, 1930. Gujarat
#
G1,GM | Resources and Development: major soil types
Alluvial soil ; 26.6 ; 81.0 ; Northern plains and eastern coastal deltas
Black soil ; 20.3 ; 76.0 ; Maharashtra, Gujarat and western Madhya Pradesh
Red and yellow soil ; 20.3 ; 83.3 ; Odisha, Chhattisgarh and the eastern Deccan
Laterite soil ; 13.6 ; 75.2 ; Karnataka, Kerala and the Western Ghats region
Arid soil ; 26.9 ; 71.4 ; Western Rajasthan
Forest soil ; 31.7 ; 77.6 ; Himalayan and other hilly areas
#
G3,GM | Water Resources: dams
Salal ; 33.14 ; 74.81 ; River Chenab. Jammu and Kashmir
Bhakra Nangal ; 31.41 ; 76.43 ; River Satluj. Himachal Pradesh and Punjab
Tehri ; 30.38 ; 78.48 ; River Bhagirathi. Uttarakhand
Rana Pratap Sagar ; 24.92 ; 75.58 ; River Chambal. Rajasthan
Sardar Sarovar ; 21.83 ; 73.75 ; River Narmada. Gujarat
Hirakud ; 21.53 ; 83.87 ; River Mahanadi. Odisha
Nagarjuna Sagar ; 16.57 ; 79.31 ; River Krishna. Telangana and Andhra Pradesh
Tungabhadra ; 15.27 ; 76.33 ; River Tungabhadra. Karnataka
#
G4,GM | Agriculture: major producing states
Rice ; 23.6 ; 87.6 ; West Bengal is a leading producer
Wheat ; 27.3 ; 80.2 ; Uttar Pradesh is a leading producer
Sugarcane ; 29.2 ; 78.0 ; Uttar Pradesh is a leading producer
Tea ; 26.7 ; 93.8 ; Assam
Coffee ; 12.6 ; 75.8 ; Karnataka
Rubber ; 9.6 ; 76.7 ; Kerala
Cotton ; 22.0 ; 71.3 ; Gujarat and Maharashtra are leading producers
Jute ; 24.9 ; 88.2 ; West Bengal
#
G5,GM | Minerals: iron ore mines, coal mines and oil fields
Mayurbhanj ; 22.0 ; 86.3 ; Iron ore. Odisha
Durg ; 21.19 ; 81.28 ; Iron ore. Chhattisgarh
Bailadila ; 18.7 ; 81.2 ; Iron ore. Chhattisgarh
Bellary (Ballari) ; 15.14 ; 76.92 ; Iron ore. Karnataka
Kudremukh ; 13.13 ; 75.25 ; Iron ore. Karnataka
Raniganj ; 23.62 ; 87.13 ; Coal. West Bengal
Bokaro ; 23.78 ; 85.8 ; Coal. Jharkhand
Talcher ; 20.95 ; 85.23 ; Coal. Odisha
Neyveli ; 11.6 ; 79.48 ; Lignite coal. Tamil Nadu
Digboi ; 27.38 ; 95.63 ; Oil field. Assam
Naharkatia ; 27.28 ; 95.33 ; Oil field. Assam
Mumbai High ; 19.4 ; 71.3 ; Offshore oil field. Arabian Sea, off Maharashtra
Bassein ; 19.1 ; 72.1 ; Offshore oil and gas field. Arabian Sea, off Maharashtra
Kalol ; 23.24 ; 72.5 ; Oil field. Gujarat
Ankaleshwar ; 21.63 ; 73.0 ; Oil field. Gujarat
#
G5,GM | Energy: thermal and nuclear power plants
Namrup ; 27.19 ; 95.33 ; Thermal. Assam
Singrauli ; 24.2 ; 82.67 ; Thermal. Madhya Pradesh
Ramagundam ; 18.76 ; 79.46 ; Thermal. Telangana
Narora ; 28.16 ; 78.41 ; Nuclear. Uttar Pradesh
Kakrapara ; 21.24 ; 73.35 ; Nuclear. Gujarat
Tarapur ; 19.83 ; 72.66 ; Nuclear. Maharashtra
Kalpakkam ; 12.56 ; 80.17 ; Nuclear. Tamil Nadu
#
G6,GM | Manufacturing: cotton textile and iron and steel centres
Mumbai ; 19.07 ; 72.88 ; Cotton textile. Maharashtra
Indore ; 22.72 ; 75.86 ; Cotton textile. Madhya Pradesh
Surat ; 21.17 ; 72.83 ; Cotton textile. Gujarat
Kanpur ; 26.45 ; 80.33 ; Cotton textile. Uttar Pradesh
Coimbatore ; 11.02 ; 76.96 ; Cotton textile. Tamil Nadu
Durgapur ; 23.52 ; 87.31 ; Iron and steel. West Bengal
Bokaro ; 23.67 ; 86.15 ; Iron and steel. Jharkhand
Jamshedpur ; 22.80 ; 86.20 ; Iron and steel. Jharkhand
Bhilai ; 21.19 ; 81.38 ; Iron and steel. Chhattisgarh
Vijayanagar ; 15.18 ; 76.65 ; Iron and steel. Karnataka
Salem ; 11.66 ; 78.15 ; Iron and steel. Tamil Nadu
#
G6,GM | Manufacturing: software technology parks
Noida ; 28.57 ; 77.32 ; Uttar Pradesh
Gandhinagar ; 23.22 ; 72.65 ; Gujarat
Mumbai ; 19.07 ; 72.88 ; Maharashtra
Pune ; 18.52 ; 73.86 ; Maharashtra
Hyderabad ; 17.39 ; 78.49 ; Telangana
Bengaluru ; 12.97 ; 77.59 ; Karnataka
Chennai ; 13.08 ; 80.27 ; Tamil Nadu
Thiruvananthapuram ; 8.52 ; 76.94 ; Kerala
#
G7,GM | Lifelines: major seaports
Kandla ; 23.03 ; 70.22 ; Gujarat
Mumbai ; 18.95 ; 72.84 ; Maharashtra
Marmagao ; 15.41 ; 73.80 ; Goa
New Mangalore ; 12.93 ; 74.82 ; Karnataka
Kochi ; 9.97 ; 76.27 ; Kerala
Tuticorin ; 8.76 ; 78.18 ; Tamil Nadu
Chennai ; 13.08 ; 80.29 ; Tamil Nadu
Visakhapatnam ; 17.69 ; 83.29 ; Andhra Pradesh
Paradip ; 20.27 ; 86.67 ; Odisha
Haldia ; 22.03 ; 88.06 ; West Bengal
#
G7,GM | Lifelines: international airports
Amritsar ; 31.71 ; 74.80 ; Raja Sansi (Sri Guru Ram Dass Jee). Punjab
Delhi ; 28.56 ; 77.10 ; Indira Gandhi
Mumbai ; 19.09 ; 72.87 ; Chhatrapati Shivaji. Maharashtra
Hyderabad ; 17.24 ; 78.43 ; Rajiv Gandhi. Telangana
Chennai ; 12.99 ; 80.17 ; Meenambakkam. Tamil Nadu
Kolkata ; 22.65 ; 88.45 ; Netaji Subhash Chandra Bose. West Bengal
""", 9: """
9G1,9GM | Physical features of India
Himalayas ; 30.6 ; 79.9 ; Young fold mountains along the north
Northern Plains ; 26.4 ; 82.3 ; Formed by the Indus, Ganga and Brahmaputra systems
Thar Desert ; 27.0 ; 71.2 ; Western Rajasthan
Aravalli ; 25.2 ; 73.6 ; Very old fold mountains. Rajasthan
Chota Nagpur Plateau ; 23.4 ; 85.3 ; Jharkhand, rich in minerals
Deccan Plateau ; 18.2 ; 76.8 ; South of the Narmada
Western Ghats ; 14.6 ; 74.8 ; Along the west coast
Eastern Ghats ; 17.9 ; 82.3 ; Broken hills along the east coast
#
9G4,9GM | Biosphere reserves in India
Nanda Devi ; 30.4 ; 79.8 ; Uttarakhand
Manas ; 26.7 ; 91.0 ; Assam
Sundarbans ; 21.9 ; 88.9 ; West Bengal
Simlipal ; 21.85 ; 86.35 ; Odisha
Pachmarhi ; 22.47 ; 78.43 ; Madhya Pradesh
Nilgiri ; 11.5 ; 76.6 ; Tamil Nadu, Kerala and Karnataka
Gulf of Mannar ; 9.1 ; 79.1 ; Tamil Nadu
Great Nicobar ; 7.0 ; 93.8 ; Andaman and Nicobar Islands
#
9H1,9HM | Harappan and early sites in India
Rakhigarhi ; 29.29 ; 76.11 ; Harappan city. Haryana
Kalibangan ; 29.47 ; 74.13 ; Harappan site with a ploughed field. Rajasthan
Dholavira ; 23.89 ; 70.21 ; Harappan city with water reservoirs. Gujarat
Lothal ; 22.52 ; 72.25 ; Harappan dockyard. Gujarat
Bhimbetka ; 22.94 ; 77.61 ; Rock shelters with paintings. Madhya Pradesh
Burzahom ; 34.17 ; 74.87 ; Neolithic pit houses. Jammu and Kashmir
#
9H2,9HM | Early historical cities, ports and centres of learning
Mathura ; 27.49 ; 77.67 ; Trade and art centre. Uttar Pradesh
Ujjayini (Ujjain) ; 23.18 ; 75.78 ; Capital of Avanti. Madhya Pradesh
Vaishali ; 25.99 ; 85.13 ; Centre of the Vajji gana-sangha. Bihar
Pataliputra (Patna) ; 25.61 ; 85.14 ; Mauryan capital. Bihar
Nalanda ; 25.14 ; 85.44 ; Centre of learning. Bihar
Rajgir ; 25.03 ; 85.42 ; Early capital of Magadha. Bihar
Bharuch ; 21.70 ; 72.99 ; Port on the west coast. Gujarat
Amaravati ; 16.57 ; 80.36 ; Buddhist centre. Andhra Pradesh
Kanchipuram ; 12.83 ; 79.70 ; Pallava capital. Tamil Nadu
Arikamedu ; 11.89 ; 79.82 ; Port that traded with Rome. Puducherry
#
9H3,9HM | Forts, kingdoms and temples, 1000 to 1700 CE
Chittorgarh ; 24.89 ; 74.65 ; Fort of Mewar. Rajasthan
Haldighati ; 24.89 ; 73.70 ; Battle of 1576. Rajasthan
Khajuraho ; 24.85 ; 79.93 ; Chandela temples. Madhya Pradesh
Konark ; 19.89 ; 86.09 ; Sun Temple. Odisha
Raigad ; 18.23 ; 73.44 ; Shivaji's capital. Maharashtra
Hampi ; 15.34 ; 76.46 ; Vijayanagara capital. Karnataka
Thanjavur ; 10.78 ; 79.13 ; Brihadeshwara temple. Tamil Nadu
Saraighat (Guwahati) ; 26.18 ; 91.67 ; Ahom victory of 1671. Assam
Surat ; 21.17 ; 72.83 ; Trading port. Gujarat
Masulipatnam ; 16.19 ; 81.14 ; Trading port. Andhra Pradesh
"""}
NOTE = {10: "These are the places in the map list of CBSE's 2026-27 syllabus file. That list is still headed 2025-26, so ask your school if anything has changed. In the exam, a place can be given for you to identify or to locate and label.",
        9: "CBSE gives no fixed place list for Class 9. These are useful places from the lessons, so follow your school's list first."}
W, H, PAD = 560, 620, 12
LON0, LON1, LAT0, LAT1 = 68.0, 97.5, 6.5, 37.2
_outline = None


def _xy(lat, lon):
    k = math.cos(math.radians(22))
    s = min((W - 2 * PAD) / ((LON1 - LON0) * k), (H - 2 * PAD) / (LAT1 - LAT0))
    return PAD + (lon - LON0) * k * s, PAD + (LAT1 - lat) * s


def outline():
    global _outline
    if _outline is None:
        polys = json.loads((Path(__file__).parent / "static" / "india-outline.json").read_text())
        _outline = " ".join("M" + "L".join("%.1f %.1f" % _xy(y, x) for x, y in p) + "Z" for p in polys)
    return _outline


def _place(points):
    """Puts each number near its point without covering another point or number."""
    r, taken, out = 11, [], []
    for x, y in points:
        best = None
        for dist in (17, 26, 36, 48, 62):
            for a in range(0, 360, 30):
                bx, by = x + dist * math.cos(math.radians(a)), y + dist * math.sin(math.radians(a))
                if not (r < bx < W - r and r < by < H - r):
                    continue
                if all(math.hypot(bx - p, by - q) > 2 * r + 2 for p, q in taken) and all(math.hypot(bx - p, by - q) > r + 5 for p, q in points):
                    best = (bx, by); break
            if best:
                break
        best = best or (x, y)
        taken.append(best)
        out.append(best)
    return out


def groups(cls):
    out = []
    for block in GROUPS[cls].strip().split("\n#\n"):
        head, *rows = block.strip().splitlines()
        chapters, title = [s.strip() for s in head.split("|")]
        places, pts = [], []
        for row in rows:
            name, lat, lon, note = [s.strip() for s in row.split(" ; ")]
            places.append(dict(name=name, note=note)); pts.append(_xy(float(lat), float(lon)))
        for p, (x, y), (bx, by) in zip(places, pts, _place(pts)):
            p.update(x=round(x, 1), y=round(y, 1), bx=round(bx, 1), by=round(by, 1))
        out.append(dict(chapters=chapters.split(","), title=title, places=places))
    return out
