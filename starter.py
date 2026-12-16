"""Topic index of CBSE's four most recent sample papers, so ranking works before any import.

These are short topic labels, not the question text. Importing a paper replaces its rows.
Format: question number : topic id : marks : label
"""
BASE = "https://cbseacademic.nic.in/web_material/SQP/ClassX_%s/SocialScience-SQP.pdf"
PAPERS = {
2027: ("2026_27", """
1:vienna:1:Conservative censorship laws
2:quit-india:1:Identify the movement from a procession picture
3:silk-routes:1:Statements on the silk routes
4:print-french:1:Print culture events in order
5:conquest:2:The Spanish conquerors' weapon
6A:allegory:3:Female figures as allegory
6B:greek-war:3:Greek War and nationalism
7A:ncm-towns:5:Economic effects of Non-Cooperation
7B:cdm-groups:5:Merchants in Civil Disobedience
8:print-india:4:Print culture in India (source)
9:map-history:2:Two places on the history map
10:resource-types:1:Potential resource
11:resource-types:1:Match the resource concepts
12:mineral-occurrence:1:Placer deposits
13:iron-manganese:1:Iron ore mining region
14:textiles:1:Quality in the weaving sector
15:it-industry:1:Bengaluru and IT (assertion-reason)
16:rainwater:2:Rainwater harvesting practices
17A:cash-crops:5:Tea and coffee growing conditions
17B:rice-wheat:5:Choosing rice or wheat
18:community-forest:4:Community forest conservation (source)
19:map-geo:3:Geography map labelling
20:why-power:1:Power sharing (assertion-reason)
21:why-power:1:Prudential case for power sharing
22:party-challenges:1:Leadership without internal democracy
24:belgium:2:Power sharing in Belgium
25:dignity:2:Democracy and its citizens
26:caste:3:Caste and elections
27A:decentralisation:5:1992 amendments and local government
27B:india-federal:5:India as a federal country
28:party-need:4:Need for political parties (source)
29:goals:1:Different development goals
30:three-sectors:1:Economic activities table
31:gdp:1:Sector contribution to GDP
32:money:1:Money as a medium of exchange
33:credit-terms:1:Terms of credit
34:mnc:1:MNCs linking production
35:underemployment:3:Causes of rural underemployment
36:shg:3:SHGs and loan risk
37:globalisation-factors:3:Technology, liberalisation and globalisation
38A:hdi:5:Comparing development indicators
38B:hdi:5:Human development across states
"""),
2026: ("2025_26", """
1:sorrieu:1:Sorrieu's artwork
3:conquest:1:European migration to America
4:print-french:1:Mercier's words on tyrants
5A:silk-routes:2:Silk routes
5B:food-travels:2:New crops
6B:salt-march:3:The Salt March
7A:britain:5:Britain as a nation-state
7B:vienna:5:Treaty of Vienna
8:print-india:4:Newspapers and political associations (source)
9:map-history:2:Two places on the history map
10:resource-types:1:What resource development needs
11:soil-types:1:Soil types and crops
12:biodiversity:1:Indirect effects of poaching
13:forest-types:1:Forest classification by region
14:rainwater:1:Rooftop rainwater harvesting
15:water-scarcity:1:Krishi Sinchayee Yojana
16:farming-types:2:Rice as commercial and subsistence crop
17A:iron-manganese:5:Bauxite and the aluminium industry
17B:conventional-energy:5:Importance of coal
18:industrial-pollution:4:Pollution and waste (source)
19:map-geo:3:Dams, ports and airports on the map
20:belgium:1:Belgium's ethnic make-up
21:party-systems:1:Coalition cartoon
22:india-federal:1:Currency policy and the states
23:caste:1:Caste and democracy
24:federal-features:2:Key features of federalism
25:gender:2:Discrimination against women
26:democracy-diversity:3:Democracy and harmonious living
27A:party-need:5:Political parties
27B:party-challenges:5:Leadership succession in parties
28:sri-lanka:4:Sri Lanka and Belgium (source)
29:underemployment:1:Causes of underemployment
30:income:1:Limits of per capita income
31:three-sectors:1:Support role of the tertiary sector
32:money:1:Who issues currency notes
33:money:1:Double coincidence of wants
34:globalisation-factors:1:Effects of globalisation
35:public-private:3:Public services
36:formal-informal:3:Access to formal loans
37:globalisation-factors:3:Factors driving globalisation
38A:organised:5:Organised and unorganised sectors
38B:public-private:5:Privatisation
"""),
2025: ("2024_25", """
1:romanticism:1:Folklore and nationalism
2:land-use:1:Land under plains (pie diagram)
3:hdi:1:Infant mortality and literacy data
4:forest-types:1:Forest classification
5:community-forest:1:Joint Forest Management
6:belgium:1:Belgium's route to federation
7:sri-lanka:1:Ethnicity and majoritarianism
8:credit-terms:1:Credit for candle-making
9:india-federal:1:Special status of some states
10:napoleon:1:Napoleon cartoon
11:globalisation-factors:1:Factors driving globalisation
12:india-federal:1:Federalism in the Constitution
13:salt-march:1:Civil Disobedience events in order
14:three-sectors:1:Primary sector employment
15:print-women-india:1:Colonial-era caricatures
16:accountable:1:Corruption in democracies
17:party-systems:1:Many parties in India
18:mnc:1:Foreign investment and integration
19:gender:1:Equal treatment of women
20:communalism:1:Communalism in politics
21:agri-reforms:2:Agriculture and industry
22A:silk-routes:2:Silk routes
22B:food-travels:2:New crops
23:why-power:2:Power sharing in diverse India
24:decentralisation:2:Local government
25:print-east:3:Print in seventeenth-century China
26A:underemployment:3:Rural underemployment
26B:organised:3:Unorganised sector jobs
27:cash-crops:3:Horticulture in India
28:gender:3:Women's empowerment
29:gdp:3:Rise of the tertiary sector
30A:soil-erosion:5:Soil erosion measures
30B:soil-types:5:Soil types
31A:romanticism:5:Romanticism and nationalism
31B:vienna:5:Treaty of Vienna
32A:party-need:5:Why parties are necessary
32B:party-challenges:5:Challenges of parties
33A:shg:5:Self Help Groups
33B:money:5:Money and barter
34:rowlatt:4:Rowlatt Act (source)
35:water-scarcity:4:Water scarcity (source)
36:hdi:4:Human development measures (source)
37A:map-history:2:Two places on the history map
37B:map-geo:3:Features on the geography map
"""),
2024: ("2023_24", """
1:rowlatt:1:Rowlatt Act
2:dams:1:An ancient artificial lake
3:hdi:1:Rural literacy by gender
4:project-tiger:1:Protecting tigers
5:belgium:1:EU headquarters
6:sri-lanka:1:Majoritarianism
7:democracy-growth:1:Political equality
8:money:1:Barter and double coincidence
9:why-power:1:Effective power sharing
11:mnc:1:Effects of foreign trade
12:accountable:1:Scrutiny of decisions
13:khilafat-ncm:1:Non-Cooperation events in order
14:three-sectors:1:Sectors hit by transport disruption
15:print-east:1:Print culture in China
16:soil-types:1:Best soil for cotton
17:party-need:1:Parties and representative democracy
18:globalisation-factors:1:Meaning of globalisation
19:party-need:1:Who forms the government
20:party-systems:1:Multi-party system
21:belgium:2:Belgium's languages
22A:conquest:2:Weapons of conquest
22B:food-travels:2:Exchange of crops
23:rice-wheat:2:Suitable crop for Tamil Nadu
24:federal-features:2:Features of Indian federalism
25:print-women-india:3:Print and women's lives
26A:organised:3:Protecting unorganised workers
26B:underemployment:3:MGNREGA
27:agri-reforms:3:Agriculture supporting industry
28:india-federal:3:Union List and education
29:gdp:3:Employment and GDP shift
30A:mining-hazards:5:Effects of mining
30B:renewable-energy:5:Non-conventional energy
31A:napoleon:5:Napoleon as administrator
31B:vienna:5:Congress of Vienna
32A:party-systems:5:Multi-party system
32B:national-state:5:National and regional parties
33A:credit-terms:5:Farmer debt
33B:shg:5:Self Help Groups
34:satyagraha:4:Satyagraha (source)
35:water-scarcity:4:Maharashtra water crisis (source)
36:income:4:Per capita income (source)
37A:map-history:2:Two places on the history map
37B:map-geo:3:Features on the geography map
"""),
}

def rows():
    for year, (folder, block) in PAPERS.items():
        items = []
        for line in block.strip().splitlines():
            q, topic, marks, label = line.split(":", 3)
            items.append((q, topic, int(marks), label))
        yield year, BASE % folder, items
