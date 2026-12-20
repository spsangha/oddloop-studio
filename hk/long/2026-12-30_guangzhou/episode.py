# HK Unlocked long video, episode 1: Hong Kong to Guangzhou by high-speed train (Wed 30 Dec 2026, 20:00 HKT)
# Every line: en (caption + voice), zh (Traditional Chinese caption), optional say (what the voice reads), v (visual),
# optional hud (clock / spend), pop (fact-pop), mum (running gag), pause (extra silent seconds after the line), src (sources.md ids).
# Rule: every number on screen is in that line's English text (engine/lint.py checks it). Prices checked 20 Dec 2026;
# train numbers and times must be re-checked against the 28 Dec 2026 timetable before posting.

TITLE = "Hong Kong to Guangzhou by high-speed train"
SERIES = ("How Hong Kong Got Here", "香港點走到今日")
SUB = ("Door to Door", "門到門")
BUDGET = 1000

CHAPTERS = [
    ("1910 vs today", "1910對今日"),
    ("How the line began", "鐵路點開始"),
    ("Tickets", "買票"),
    ("West Kowloon", "西九龍站"),
    ("Guangzhou metro", "廣州地鐵"),
    ("Day plan", "一日行程"),
    ("Food", "食乜好"),
    ("What's new and next", "新變化同未來"),
    ("Mistakes and last trains", "常見錯誤同尾班車"),
    ("The bill", "埋單"),
]

L = []
def ln(ch, en, zh, v=None, **kw):
    d = dict(ch=ch, en=en, zh=zh, v=v); d.update(kw); L.append(d)

# ---------------- 0 hook ----------------
ln(0, "Hong Kong to Guangzhou: 47 minutes.", "香港去廣州：47分鐘。",
   {'k': 'split', 'phase': 1}, src=['tt'])
ln(0, "In 1910, the first trains took about 1 hour 28 minutes just to reach the border at Lo Wu.",
   "1910年，第一批火車單係去到羅湖邊境，就要大約1小時28分鐘。",
   {'k': 'split', 'phase': 0}, say="In 1910, the first trains took about an hour and 28 minutes, just to reach the border at Lo Wu.", src=['grs1'])
ln(0, "Today the fastest train runs all the way to Guangzhou South in 47 minutes.",
   "今日最快嘅高鐵，47分鐘直達廣州南。", {'k': 'split', 'phase': 2}, src=['tt'])
ln(0, "This is Kit. Kit has 1 day, 1,000 Hong Kong dollars, and 1 rule.",
   "呢位係阿Kit。佢有一日、港幣1,000元，同埋一條規矩。",
   {'k': 'kit', 'set': 'home', 'pose': 'wave', 'tag': ("HK$1,000 · 1 day", "港幣1,000元 · 1日")}, hud={'spend': 0})
ln(0, "Kit loves trains, hates queues, and always says: just one more photo.",
   "阿Kit鍾意火車、憎排隊，口頭禪係：「影多張就走。」",
   {'k': 'kit', 'set': 'home', 'pose': 'photo', 'tag': ("Just one more photo", "影多張就走")})
ln(0, "Be on the last train home: 9:28 pm from Guangzhou South.",
   "一定要搭到尾班車返香港：晚上9:28，廣州南開。",
   {'k': 'num', 'num': '9:28', 'unit': 'PM', 'en': 'Last train home', 'zh': '尾班車返香港', 'icon': 'clock'}, src=['tt'])
ln(0, "Spoiler: at 9:10 pm, Kit is still on the metro.", "劇透：晚上9:10，阿Kit仲喺地鐵上面。",
   {'k': 'kit', 'set': 'metro', 'pose': 'panic', 'night': True, 'tag': ("9:10 PM", "晚上9:10")})
ln(0, "Will Kit make it? Stay to find out, and see how this railway began 116 years ago.",
   "阿Kit趕唔趕得切？睇落去，順便睇吓呢條鐵路116年前點樣開始。",
   {'k': 'kit', 'set': 'home', 'pose': 'look', 'tag': ("116 years", "116年")})
ln(0, "7:40 am, Sha Tin. Kit taps in for the MTR to Austin: 11 dollars.",
   "早上7:40，沙田。阿Kit入閘搭港鐵去柯士甸：11元。",
   {'k': 'kit', 'set': 'street', 'pose': 'walk', 'tag': ("Sha Tin → Austin HK$11", "沙田 → 柯士甸 11元")},
   hud={'clock': '07:40', 'spend': 11}, src=['mtrfare'], say="7:40 am, Sha Tin. Kit taps in for the MTR to Austin. 11 dollars.")
ln(0, "Mum is already texting.", "媽媽已經傳緊訊息。",
   {'k': 'kit', 'set': 'mtr', 'pose': 'phone'}, mum=("食咗早餐未？", "Had breakfast?"))
ln(0, "Fun fact: Sha Tin was one of the 7 stations that opened on this line in 1910.",
   "有趣嘅係：沙田站正正係1910年通車嗰陣嘅7個車站之一。",
   {'k': 'kit', 'set': 'mtr', 'pose': 'stand'}, pop=("Sha Tin station: since 1910", "沙田站：1910年已經有"), src=['kcrc'])

# ---------------- 1 history ----------------
ln(1, "Chapter 1: how this line began.", "第1章：呢條鐵路點樣開始。", {'k': 'chap'}, pause=0.4)
ln(1, "In 1898, a British company won the right to build a railway from Kowloon to Canton.",
   "1898年，一間英國公司取得興建由九龍到廣州鐵路嘅權利。",
   {'k': 'tl', 'year': '1898', 'art': 'deal', 'en': 'The concession', 'zh': '取得築路權'}, src=['kcrc'])
ln(1, "In late 1904, Hong Kong's government decided to build the British section itself.",
   "1904年底，香港政府決定自己興建英段。",
   {'k': 'tl', 'year': '1904', 'art': 'plan', 'en': 'Government builds it', 'zh': '政府自己起'}, src=['kcrc'])
ln(1, "Work started in 1905. The hardest job was the Beacon Hill Tunnel, and workers also fought malaria.",
   "1905年動工。最難係筆架山隧道，工人仲要對抗瘧疾。",
   {'k': 'tl', 'year': '1905', 'art': 'tunnel', 'en': 'Beacon Hill Tunnel', 'zh': '筆架山隧道'}, src=['kcrc'])
ln(1, "On 1 October 1910, the British section opened: single track, steam engines, 7 stations.",
   "1910年10月1日，英段通車：單軌、蒸汽火車、7個車站。",
   {'k': 'tl', 'year': '1910', 'art': 'steam', 'en': 'Opening day', 'zh': '通車'}, src=['kcrc'],
   say="On the 1st of October 1910, the British section opened. Single track, steam engines, 7 stations.")
ln(1, "It ran about 35 kilometres, from a temporary terminus in Tsim Sha Tsui to Lo Wu.",
   "全長大約35公里，由尖沙咀臨時總站去到羅湖。",
   {'k': 'tl', 'year': '1910', 'art': 'steam', 'en': 'About 35 km', 'zh': '約35公里'}, src=['grs1'])
ln(1, "The Chinese section reached Canton on 5 October 1911, just 5 days before the uprising that brought down the Qing dynasty.",
   "1911年10月5日，華段通到廣州，只係早過推翻清朝嘅起義5日。",
   {'k': 'tl', 'year': '1911', 'art': 'canton', 'en': 'Through to Canton', 'zh': '直通廣州'},
   pop=("5 days before the revolution", "辛亥革命前5日"), src=['kcrc'],
   say="The Chinese section reached Canton on the 5th of October 1911, just 5 days before the uprising that brought down the Qing dynasty.")
ln(1, "In 1916, the grand terminus opened in Tsim Sha Tsui. Its clock tower, finished in 1915, still stands.",
   "1916年，尖沙咀總站啟用。1915年建成嘅鐘樓，今日仲企喺度。",
   {'k': 'tl', 'year': '1916', 'art': 'terminus', 'en': 'Kowloon terminus', 'zh': '九龍總站'}, src=['kcrc', 'amo'])
ln(1, "Then: a clock tower by the harbour. Now: trains leave from under a giant glass roof in West Kowloon.",
   "當年：海邊一座鐘樓。而家：高鐵喺西九龍一個巨型玻璃屋頂下面開出。",
   {'k': 'cmp'}, src=['amo', 'cso'])
ln(1, "Then came war. In 1938 the Japanese army cut the line, and in 1941 Hong Kong itself was invaded.",
   "之後係戰爭。1938年日軍切斷鐵路，1941年香港亦被入侵。",
   {'k': 'tl', 'year': '1938', 'art': 'war', 'en': 'War cuts the line', 'zh': '戰爭切斷鐵路'}, src=['kcrc'])
ln(1, "In 1949, through trains to Canton stopped, for almost 30 years.",
   "1949年，直通車停駛，一停就差唔多30年。",
   {'k': 'tl', 'year': '1949', 'art': 'stop', 'en': 'Through trains stop', 'zh': '直通車停駛'}, src=['kcrc'])
ln(1, "Diesel engines arrived in 1955, and the last steam engines retired in 1962.",
   "1955年開始用柴油火車，1962年蒸汽火車全部退役。",
   {'k': 'tl', 'year': '1955', 'art': 'diesel', 'en': 'Diesel era', 'zh': '柴油年代'}, src=['kcrc'])
ln(1, "In 1975 the terminus moved to Hung Hom, and in 1979 through trains to Guangzhou came back.",
   "1975年總站搬去紅磡，1979年廣州直通車恢復行駛。",
   {'k': 'tl', 'year': '1979', 'art': 'hunghom', 'en': 'Through trains return', 'zh': '直通車復駛'}, src=['kcrc', 'grs2'])
ln(1, "By 1983, the line to Lo Wu was fully electric and double track.",
   "到1983年，去羅湖嘅鐵路已經全面電氣化同雙軌。",
   {'k': 'tl', 'year': '1983', 'art': 'electric', 'en': 'Electric and double track', 'zh': '電氣化雙軌'}, src=['kcrc'])
ln(1, "In 1998, new double-deck through trains started running to Guangzhou.",
   "1998年，新嘅雙層直通車開始行駛廣州。",
   {'k': 'tl', 'year': '1998', 'art': 'electric', 'en': 'Double-deck through trains', 'zh': '雙層直通車'}, src=['ktt'])
ln(1, "In 2007, the KCR and MTR merged, and the old line became part of the MTR.",
   "2007年，九鐵同地鐵合併，呢條老鐵路成為港鐵一部分。",
   {'k': 'tl', 'year': '2007', 'art': 'electric', 'en': 'Rail merger', 'zh': '兩鐵合併'}, src=['merger'])
ln(1, "Then the big one: a 26 kilometre high-speed tunnel to the border, started in 2010.",
   "然後係大工程：2010年開工、長26公里嘅高鐵隧道。",
   {'k': 'tl', 'year': '2010', 'art': 'bore', 'en': '26 km tunnel', 'zh': '26公里隧道'}, src=['hyd'])
ln(1, "It was meant to open in 2015. It finally opened on 23 September 2018, and the budget grew to about 84.4 billion dollars.",
   "原定2015年通車，最後2018年9月23日先開，預算增至約844億元。",
   {'k': 'tl', 'year': '2018', 'art': 'hsr', 'en': 'HK$84.4bn', 'zh': '約844億元'},
   pop=("3 years late", "遲咗3年"), src=['news18', 'tlb15'],
   say="It was meant to open in 2015. It finally opened on the 23rd of September 2018, and the budget grew to about 84.4 billion dollars. 3 years late.")
ln(1, "On opening day, trains from West Kowloon reached 44 destinations.",
   "通車首日，西九龍直達44個站。",
   {'k': 'tl', 'year': '2018', 'art': 'hsr', 'en': '44 destinations', 'zh': '44個目的地'}, src=['news18'])
ln(1, "It also brought co-location: mainland officers working inside West Kowloon, so both border checks happen in one place.",
   "同時引入「一地兩檢」：內地人員喺西九龍站內執法，兩邊過關一次過。",
   {'k': 'tl', 'year': '2018', 'art': 'colocation', 'en': 'Co-location', 'zh': '一地兩檢'}, src=['coloc'])
ln(1, "It was hotly debated, and it took effect on 4 September 2018.",
   "當年爭議好大，2018年9月4日開始實施。",
   {'k': 'tl', 'year': '2018', 'art': 'debate', 'en': 'A big debate', 'zh': '爭議好大'}, src=['coloc'],
   say="It was hotly debated, and it took effect on the 4th of September 2018.")
ln(1, "Covid shut the line in January 2020. It reopened on 15 January 2023.",
   "2020年1月，疫情令高鐵停駛；2023年1月15日先恢復。",
   {'k': 'tl', 'year': '2023', 'art': 'covid', 'en': 'Back after Covid', 'zh': '疫後復駛'}, src=['tlb23'],
   say="Covid shut the line in January 2020. It reopened on the 15th of January 2023.")
ln(1, "In June 2024, overnight sleeper trains to Beijing and Shanghai began.",
   "2024年6月，開始有去北京同上海嘅臥鋪列車。",
   {'k': 'tl', 'year': '2024', 'art': 'hsr', 'en': 'Sleeper trains', 'zh': '臥鋪列車'}, src=['sleeper'],
   pop=("Overnight to Beijing and Shanghai", "過夜直達京滬"))
ln(1, "And in 2024, the old intercity through trains from Hung Hom ended for good.",
   "2024年，紅磡城際直通車正式成為歷史。",
   {'k': 'tl', 'year': '2024', 'art': 'end', 'en': 'Hung Hom through trains end', 'zh': '紅磡直通車結束'}, src=['immd'])
ln(1, "Quiz 1. A second-class ticket from West Kowloon to Guangzhou South today: 151, 251 or 351 dollars?",
   "第1題：今日西九龍去廣州南二等座幾錢？151、251定351元？",
   {'k': 'quiz', 'q': ("Second class to Guangzhou South?", "去廣州南二等座？"), 'opts': ['HK$151', 'HK$251', 'HK$351'], 'ans': 1, 'reveal': False},
   pause=3.0, quiz=True)
ln(1, "Answer: 251 Hong Kong dollars.", "答案：港幣251元。",
   {'k': 'quiz', 'q': ("Second class to Guangzhou South?", "去廣州南二等座？"), 'opts': ['HK$151', 'HK$251', 'HK$351'], 'ans': 1, 'reveal': True}, src=['fare'])

# ---------------- 2 tickets ----------------
ln(2, "Chapter 2: tickets.", "第2章：買票。", {'k': 'chap'}, pause=0.4)
ln(2, "Second class to Guangzhou South is 251 dollars. First class is 402.",
   "去廣州南二等座251元，一等座402元。",
   {'k': 'num', 'num': 'HK$251', 'unit': '2ND', 'en': 'First class HK$402', 'zh': '一等座 402元', 'icon': 'ticket'}, src=['fare'])
ln(2, "Hong Kong dollar fares are reset each month by the exchange rate, so check before you buy.",
   "港幣票價每月按匯率調整，買票前記得再確認。",
   {'k': 'steps', 'items': [("Fares follow the exchange rate", "票價跟匯率", 'fx'), ("Reset each month", "每月調整", 'cal'), ("Check before you buy", "買前再確認", 'tick')], 'hi': 1}, src=['farerule'])
ln(2, "Buy on the 12306 website or app, from appointed travel agents, or at West Kowloon station.",
   "可以喺12306網站或App、指定旅行社，或者西九龍站買票。",
   {'k': 'steps', 'items': [("12306 website or app", "12306網站或App", 'phone'), ("Appointed travel agents", "指定旅行社", 'shop'), ("West Kowloon ticket office", "西九龍站售票處", 'ticket')], 'hi': 0},
   say="Buy on the 1 2 3 0 6 website or app, from appointed travel agents, or at West Kowloon station.", src=['td'])
ln(2, "Use the same document to buy and to travel: a Home Return Permit or a passport.",
   "買票同乘車要用同一份證件：回鄉證或者護照。",
   {'k': 'steps', 'items': [("Home Return Permit", "回鄉證", 'card'), ("or passport", "或者護照", 'book'), ("Same one to buy and travel", "買票乘車同一份", 'tick')], 'hi': 2}, src=['process'])
ln(2, "Your Hong Kong ID card on its own is not enough.", "單靠香港身份證唔夠。",
   {'k': 'kit', 'set': 'concourse', 'pose': 'shock', 'tag': ("HKID alone: not enough", "淨係身份證：唔夠")}, mum=("帶咗回鄉證未？", "Got your permit?"), src=['process'])
ln(2, "Children pay 126 dollars in second class.", "小童二等座126元。",
   {'k': 'num', 'num': 'HK$126', 'unit': 'CHILD', 'en': 'Child, second class', 'zh': '小童二等座', 'icon': 'ticket'}, src=['fare'])
ln(2, "Kit's ticket: 251 dollars. Spent so far: 262.", "阿Kit張車票251元。到目前用咗262元。",
   {'k': 'kit', 'set': 'concourse', 'pose': 'ticket', 'tag': ("Spent HK$262", "已用262元")}, hud={'spend': 262})
ln(2, "And stay to the end: there is a cheaper-ticket trick most people miss.",
   "記住睇到最後：有個平啲嘅買票方法，好多人都唔知。",
   {'k': 'kit', 'set': 'concourse', 'pose': 'wink', 'tag': ("Ticket trick: later", "平票秘技：稍後")})

# ---------------- 3 West Kowloon ----------------
ln(3, "Chapter 3: West Kowloon.", "第3章：西九龍站。", {'k': 'chap'}, pause=0.4)
ln(3, "8:15 am. Kit arrives about 50 minutes before the 9:08 train.",
   "早上8:15，阿Kit喺9:08班車開出前大約50分鐘到站。",
   {'k': 'kit', 'set': 'concourse', 'pose': 'walk', 'tag': ("8:15 → 9:08", "8:15 → 9:08")}, hud={'clock': '08:15'}, src=['tt'])
ln(3, "The station is huge: about 11 hectares, mostly underground.",
   "個站好大：大約11公頃，大部分喺地底。",
   {'k': 'sec', 'hi': 'ALL', 'note': ("About 11 hectares", "約11公頃")}, src=['cso'])
ln(3, "Level B1: ticket and ID check. It stops 30 minutes before departure.",
   "B1層：驗票同核對證件，開車前30分鐘截止。",
   {'k': 'sec', 'hi': 'B1', 'note': ("Stops 30 min before", "開車前30分鐘截止")}, src=['process'])
ln(3, "Then security, then level B3: Hong Kong and mainland border checks in one go.",
   "跟住安檢，再去B3層：香港同內地出入境一次過。",
   {'k': 'sec', 'hi': 'B3', 'note': ("Both border checks", "兩地出入境")}, src=['process'])
ln(3, "Boarding gates open 15 minutes before departure and close 5 minutes before.",
   "月台閘口開車前15分鐘開，5分鐘前關。",
   {'k': 'sec', 'hi': 'B4', 'note': ("Open 15 · close 5 min before", "開車前15分鐘開 · 5分鐘關")}, src=['process'])
ln(3, "Normally it all takes 30 to 45 minutes. On holidays, allow 2 hours.",
   "平時成個程序30至45分鐘；假期預2個鐘。",
   {'k': 'num', 'num': '30-45', 'unit': 'MIN', 'en': 'Holidays: allow 2 hours', 'zh': '假期預2個鐘', 'icon': 'clock'}, src=['process'])
ln(3, "9:08. The doors close, and Kit is on board, with time to spare. This time.",
   "9:08，車門關上，阿Kit夠時間上車。今次啫。",
   {'k': 'kit', 'set': 'train', 'pose': 'sit', 'tag': ("9:08 departure", "9:08 開車")}, hud={'clock': '09:08'})
ln(3, "Out through the tunnel, over the border, and into Guangdong.",
   "穿過隧道、越過邊境，駛入廣東。",
   {'k': 'map', 'm': 'hsr', 'prog': [0.0, 0.55]})
ln(3, "Halfway there. Still to come: the 9 pm race for the last train.",
   "行程去到一半。之後仲有：晚上9點衝尾班車。",
   {'k': 'map', 'm': 'hsr', 'prog': [0.55, 0.75]}, pop=("Coming up: the 9 pm race", "稍後：晚上9點大衝刺"))
ln(3, "10:08: Guangzhou South.", "10:08：廣州南。",
   {'k': 'map', 'm': 'hsr', 'prog': [0.75, 1.0]}, hud={'clock': '10:08'}, src=['tt'])

# ---------------- 4 metro ----------------
ln(4, "Chapter 4: the Guangzhou metro.", "第4章：廣州地鐵。", {'k': 'chap'}, pause=0.4)
ln(4, "Guangzhou South is a giant station far south of the centre, served by Lines 2, 7 and 22.",
   "廣州南站好大，離市中心好遠，有2號、7號同22號線。",
   {'k': 'kit', 'set': 'gzsouth', 'pose': 'look', 'tag': ("Lines 2 · 7 · 22", "2號 · 7號 · 22號線")}, src=['gzs'])
ln(4, "Since 12 October 2025, you can tap a foreign Visa, Mastercard, Amex or JCB card at every station.",
   "2025年10月12日起，全線地鐵站都可以拍海外Visa、萬事達、美國運通或JCB卡。",
   {'k': 'steps', 'items': [("Tap a foreign bank card", "拍海外銀行卡", 'card'), ("Visa · Mastercard · Amex · JCB", "Visa · 萬事達 · 美國運通 · JCB", 'tick'), ("Every station", "全線車站", 'pin')], 'hi': 0},
   src=['gzcard'], say="Since the 12th of October 2025, you can tap a foreign Visa, Mastercard, Amex or JCB card at every station.")
ln(4, "Kit taps the wrong reader. Twice.", "阿Kit拍錯咗位，仲要拍兩次。",
   {'k': 'kit', 'set': 'gate', 'pose': 'tap'})
ln(4, "Quiz 2. What does the shortest metro ride cost: 1, 2 or 5 yuan?",
   "第2題：最短嘅地鐵車程幾錢？1、2定5元人民幣？",
   {'k': 'quiz', 'q': ("Shortest metro ride?", "最短地鐵車程？"), 'opts': ['¥1', '¥2', '¥5'], 'ans': 1, 'reveal': False}, pause=3.0, quiz=True)
ln(4, "Answer: 2 yuan. And no ride costs more than 20.", "答案：2元人民幣。最貴都唔會超過20元。",
   {'k': 'quiz', 'q': ("Shortest metro ride?", "最短地鐵車程？"), 'opts': ['¥1', '¥2', '¥5'], 'ans': 1, 'reveal': True}, src=['gzfare'])
ln(4, "Line 2 to Gongyuanqian takes about 30 to 36 minutes and costs 5 yuan. With the walk, allow 50 minutes.",
   "坐2號線去公園前大約30至36分鐘，5元人民幣；連行路預50分鐘。",
   {'k': 'map', 'm': 'gz', 'route': 'south', 'note': ("Line 2 · ¥5 · 30-36 min", "2號線 · 5元 · 30至36分鐘")}, src=['gzs'])
ln(4, "For the whole day, Kit spends about 20 yuan on the metro: around 23 Hong Kong dollars.",
   "成日地鐵大約用20元人民幣，即係約23港元。",
   {'k': 'kit', 'set': 'metro', 'pose': 'sit', 'tag': ("Metro: ¥20 ≈ HK$23", "地鐵：20元 ≈ 23港元")}, src=['fx'])
ln(4, "Running total: 285 dollars.", "累計：285元。",
   {'k': 'kit', 'set': 'metro', 'pose': 'stand', 'tag': ("Spent HK$285", "已用285元")}, hud={'spend': 285})

# ---------------- 5 day plan ----------------
ln(5, "Chapter 5: the day plan.", "第5章：一日行程。", {'k': 'chap'}, pause=0.4)
ln(5, "4 stops, all on the metro.", "4個站，全部坐地鐵到。",
   {'k': 'map', 'm': 'gz', 'route': 'pins', 'hi': -1})
ln(5, "Stop 1, at 11 am: Beijing Road. Under glass in the street, you can see 11 layers of old roads, from the Tang dynasty to the Republic.",
   "第1站，早上11點：北京路。街上玻璃下面，可以見到由唐朝到民國嘅11層古道。",
   {'k': 'kit', 'set': 'beijingrd', 'pose': 'look', 'tag': ("11 layers of road", "11層古道")}, hud={'clock': '11:00'}, src=['bjl'])
ln(5, "They were found in 2002, and it's free to see, day and night.",
   "2002年發現，免費參觀，日夜都開。",
   {'k': 'kit', 'set': 'glass', 'pose': 'look', 'tag': ("Found 2002 · free", "2002年發現 · 免費")}, src=['bjl'])
ln(5, "The glass display runs about 44 metres. Kit reads every sign.",
   "玻璃展示區長約44米。阿Kit逐個牌睇晒。",
   {'k': 'kit', 'set': 'glass', 'pose': 'look', 'tag': ("About 44 m of glass", "玻璃展示約44米")}, src=['bjl'])
ln(5, "This street has been the heart of the city for more than 2,200 years.",
   "呢度做咗城市中心超過2,200年。",
   {'k': 'num', 'num': '2,200', 'unit': 'YEARS', 'en': "The city's old axis", 'zh': '廣州古中軸', 'icon': 'pin'},
   pop=("Older than Hong Kong's city by far", "比香港城市歷史長得多"), src=['bjl'])
ln(5, "Stop 2, at 1:30 pm: the Chen Clan Ancestral Hall, built from 1888 to 1894 by Chen families from 72 counties.",
   "第2站，下晝1:30：陳家祠，1888至1894年由72個縣嘅陳氏族人合力興建。",
   {'k': 'kit', 'set': 'chenclan', 'pose': 'photo', 'tag': ("Built 1888-1894", "1888至1894年建成")}, hud={'clock': '13:30'}, src=['chen'])
ln(5, "Tickets are 10 yuan, about 12 dollars. It opens 9 to 5:30, and closes 1 day a week.",
   "門票10元人民幣，約12港元；9點至5點半開放，每星期休館1日。",
   {'k': 'num', 'num': '¥10', 'unit': '≈HK$12', 'en': 'Open 9 to 5:30', 'zh': '9點至5點半', 'icon': 'ticket'}, src=['chen', 'fx'])
ln(5, "Stop 3, at 3:30 pm: Shamian Island, a British and French concession from 1859.",
   "第3站，下晝3:30：沙面，1859年起係英法租界。",
   {'k': 'kit', 'set': 'shamian', 'pose': 'walk', 'tag': ("Concession from 1859", "1859年起租界")}, hud={'clock': '15:30'}, src=['shamian'])
ln(5, "About 150 European-style buildings survive, and walking around is free.",
   "島上保留咗大約150座歐式建築，散步免費。",
   {'k': 'kit', 'set': 'shamian', 'pose': 'look', 'tag': ("150 old buildings · free", "150座建築 · 免費")}, src=['shamian'])
ln(5, "Kit takes 1 more photo. Then 40 more.", "阿Kit話影多張，結果影咗40張。",
   {'k': 'kit', 'set': 'shamian', 'pose': 'photo', 'tag': ("1 more photo… 40", "影多張…40張")})
ln(5, "Stop 4, at 5:30 pm: Canton Tower at dusk. It's 600 metres tall, and tickets start at 150 yuan: about 176 dollars.",
   "第4站，下晝5:30：黃昏去廣州塔。塔高600米，門票150元人民幣起，約176港元。",
   {'k': 'kit', 'set': 'tower', 'pose': 'look', 'tag': ("600 m · from ¥150", "600米 · 150元起")}, hud={'clock': '17:30'}, src=['tower', 'fx'])
ln(5, "Higher decks cost more, up to 398 yuan. Kit sticks to the 150 yuan ticket.",
   "越高越貴，最貴398元人民幣。阿Kit揀150元嗰張。",
   {'k': 'num', 'num': '¥150', 'unit': 'KIT', 'en': 'Higher decks up to ¥398', 'zh': '最高398元', 'icon': 'ticket'}, src=['tower'])
ln(5, "Mum wants a photo.", "媽媽要相。",
   {'k': 'kit', 'set': 'tower', 'pose': 'photo'}, mum=("影張相嚟睇吓", "Send me a photo"))
ln(5, "Sights so far: 188 dollars. Running total: 473.", "景點用咗188元，累計473元。",
   {'k': 'kit', 'set': 'tower', 'pose': 'stand', 'tag': ("Spent HK$473", "已用473元")}, hud={'spend': 473})

# ---------------- 6 food ----------------
ln(6, "Chapter 6: food.", "第6章：食乜好。", {'k': 'chap'}, pause=0.4)
ln(6, "Guangzhou is the home of Cantonese cooking, and Kit came hungry.",
   "廣州係粵菜嘅老家，阿Kit專登空肚出發。",
   {'k': 'kit', 'set': 'food', 'dish': 'dimsum', 'pose': 'eat'})
ln(6, "Quiz 3. A bowl of wonton noodles in Guangzhou: about 25, 60 or 100 yuan?",
   "第3題：廣州一碗雲吞麵大約幾錢？25、60定100元人民幣？",
   {'k': 'quiz', 'q': ("A bowl of wonton noodles?", "一碗雲吞麵？"), 'opts': ['¥25', '¥60', '¥100'], 'ans': 0, 'reveal': False}, pause=3.0, quiz=True)
ln(6, "Answer: about 25. Most bowls cost 15 to 40 yuan.", "答案：大約25元。一般15至40元人民幣。",
   {'k': 'quiz', 'q': ("A bowl of wonton noodles?", "一碗雲吞麵？"), 'opts': ['¥25', '¥60', '¥100'], 'ans': 0, 'reveal': True}, src=['food1'])
ln(6, "Dim sum: plan on 60 to 120 yuan a person. Kit spends about 80, around 94 dollars.",
   "飲茶：每人預60至120元人民幣。阿Kit用咗大約80元，約94港元。",
   {'k': 'kit', 'set': 'food', 'dish': 'dimsum', 'pose': 'eat', 'tag': ("Dim sum ¥80 ≈ HK$94", "點心 80元 ≈ 94港元")}, src=['food1', 'fx'])
ln(6, "Wonton noodles: Kit's bowl is 25 yuan, about 29 dollars.", "雲吞麵：阿Kit碗25元，約29港元。",
   {'k': 'kit', 'set': 'food', 'dish': 'noodles', 'pose': 'eat', 'tag': ("Wonton ¥25 ≈ HK$29", "雲吞麵 25元 ≈ 29港元")}, src=['food1', 'fx'])
ln(6, "Roast goose: 35 to 80 yuan a serving. Kit picks one at 60, about 70 dollars.",
   "燒鵝：每份35至80元人民幣。阿Kit揀咗60元嗰份，約70港元。",
   {'k': 'kit', 'set': 'food', 'dish': 'goose', 'pose': 'eat', 'tag': ("Roast goose ¥60 ≈ HK$70", "燒鵝 60元 ≈ 70港元")}, src=['food2', 'fx'])
ln(6, "Tip: the Tao Tao Ju teahouse traces its story back to 1880.", "小貼士：陶陶居嘅歷史可以追溯到1880年。",
   {'k': 'kit', 'set': 'food', 'dish': 'dimsum', 'pose': 'stand', 'tag': ("Tao Tao Ju · since 1880", "陶陶居 · 1880年")}, src=['taotao'])
ln(6, "Running total: 666 dollars. In Chinese, a lucky number.", "累計666元。六六大順，好意頭。",
   {'k': 'num', 'num': 'HK$666', 'unit': 'SO FAR', 'en': 'Lucky number', 'zh': '六六大順', 'icon': 'coin'}, hud={'spend': 666})
ln(6, "Mum checks in again.", "媽媽又嚟問。",
   {'k': 'kit', 'set': 'food', 'dish': 'goose', 'pose': 'phone'}, mum=("食咗飯未？", "Have you eaten?"))
ln(6, "Yes, Mum. 3 times.", "食咗喇，媽。食咗3餐。",
   {'k': 'kit', 'set': 'food', 'dish': 'goose', 'pose': 'wave', 'tag': ("3 meals", "3餐")})

# ---------------- 7 new / next ----------------
ln(7, "Chapter 7: what's new, and what's coming.", "第7章：新變化，同埋未來。", {'k': 'chap'}, pause=0.4)
ln(7, "Since 5 November 2025, West Kowloon has been an entry port for China's 240-hour visa-free transit, for travellers heading on to a third country or region.",
   "2025年11月5日起，西九龍站成為240小時過境免簽口岸，適用於前往第三國或地區嘅旅客。",
   {'k': 'num', 'num': '240', 'unit': 'HOURS', 'en': 'Visa-free transit', 'zh': '過境免簽', 'icon': 'pin'}, src=['nia'],
   say="Since the 5th of November 2025, West Kowloon has been an entry port for China's 240-hour visa-free transit, for travellers heading on to a third country or region.")
ln(7, "In January 2026, direct destinations rose to 110. From 28 December, it's 135.",
   "2026年1月，直達站增至110個；12月28日起，再增至135個。",
   {'k': 'num', 'num': '135', 'unit': 'STOPS', 'en': 'Direct from West Kowloon', 'zh': '西九龍直達站', 'icon': 'train'}, src=['mtr26a', 'mtr26b'],
   say="In January 2026, direct destinations rose to 110. From the 28th of December, it's 135.")
ln(7, "New from 28 December: a direct train to Qingdao, and the Shanghai sleeper now continues to Nanjing South.",
   "12月28日起：新增直達青島列車，上海臥鋪亦延伸到南京南。",
   {'k': 'map', 'm': 'china'}, src=['td', 'mtr26b'],
   say="New from the 28th of December: a direct train to Qingdao, and the Shanghai sleeper now continues to Nanjing South.")
ln(7, "Next: Kwu Tung station near the border is due in 2027.", "未來：近邊境嘅古洞站預計2027年落成。",
   {'k': 'fut', 'hi': 0}, src=['gia'])
ln(7, "By 2030, Hung Shui Kiu station is due on the Tuen Ma line.", "到2030年，屯馬綫洪水橋站預計落成。",
   {'k': 'fut', 'hi': 1}, src=['gia'])
ln(7, "The Northern Link should open by 2034 or earlier.", "北環線目標2034年或之前通車。",
   {'k': 'fut', 'hi': 2}, src=['nol'])
ln(7, "And a rail link from Hung Shui Kiu to Qianhai in Shenzhen, about 15 minutes, is targeted for 2035.",
   "洪水橋去深圳前海嘅港深西部鐵路，約15分鐘，目標2035年通車。",
   {'k': 'fut', 'hi': 3}, src=['hswrl', 'nm'])
ln(7, "So your 2030s day trip may start much closer to the border.", "到2030年代，你嘅一日遊可能喺近邊境開始。",
   {'k': 'fut', 'hi': 4})

# ---------------- 8 mistakes / last trains ----------------
ln(8, "Chapter 8: mistakes, and the last train.", "第8章：常見錯誤，同埋尾班車。", {'k': 'chap'}, pause=0.4)
ln(8, "Mistake 1: Guangzhou South and Guangzhou East are different stations. Check your ticket.",
   "錯誤1：廣州南同廣州東係兩個唔同嘅站，睇清楚車票。",
   {'k': 'steps', 'items': [("Guangzhou South", "廣州南", 'pin'), ("Guangzhou East", "廣州東", 'pin'), ("Not the same station", "唔係同一個站", 'cross')], 'hi': 2}, src=['fare'])
ln(8, "Mistake 2: bringing only your ID card. Bring the document you bought the ticket with.",
   "錯誤2：淨係帶身份證。要帶買票用嘅證件。",
   {'k': 'steps', 'items': [("HKID card alone", "淨係身份證", 'cross'), ("Permit or passport", "回鄉證或護照", 'card'), ("The one you bought with", "買票用嗰份", 'tick')], 'hi': 0}, src=['process'])
ln(8, "Mistake 3: leaving too late for Guangzhou South. From the centre, allow about 50 minutes.",
   "錯誤3：太遲先去廣州南。由市中心出發，預大約50分鐘。",
   {'k': 'num', 'num': '50', 'unit': 'MIN', 'en': 'Centre to Guangzhou South', 'zh': '市中心去廣州南', 'icon': 'clock'}, src=['gzs'])
ln(8, "Back to Kit. 8:25 pm: one more photo of the goose.", "返到阿Kit度。晚上8:25：再影多張燒鵝相。",
   {'k': 'kit', 'set': 'food', 'dish': 'goose', 'pose': 'photo', 'night': True, 'tag': ("8:25 PM", "晚上8:25")}, hud={'clock': '20:25'})
ln(8, "9:10 pm: still on the metro, as promised.", "晚上9:10：好似之前講，仲喺地鐵上面。",
   {'k': 'kit', 'set': 'metro', 'pose': 'panic', 'night': True, 'tag': ("9:10 PM", "晚上9:10")}, hud={'clock': '21:10'})
ln(8, "9:14: Guangzhou South. Security, ticket check, run.", "9:14：廣州南。安檢、驗票、衝！",
   {'k': 'kit', 'set': 'gzsouth', 'pose': 'run', 'night': True, 'tag': ("9:14", "9:14")}, hud={'clock': '21:14'})
ln(8, "9:22: through the gate. 9:28: doors close. Kit made it.", "9:22過閘。9:28關門。阿Kit趕到！",
   {'k': 'kit', 'set': 'train', 'pose': 'cheer', 'night': True, 'tag': ("9:28 · made it", "9:28 · 趕到")}, hud={'clock': '21:28'})
ln(8, "On this timetable, the last train back is G6587 at 9:28 pm, arriving West Kowloon at 10:33.",
   "依照呢個時間表，最後一班返香港係晚上9:28嘅G6587，10:33到西九龍。",
   {'k': 'num', 'num': '9:28', 'unit': 'G6587', 'en': 'Arrives 10:33 pm', 'zh': '晚上10:33到', 'icon': 'train'}, src=['tt'],
   say="On this timetable, the last train back is G 6 5 8 7, at 9:28 pm, arriving West Kowloon at 10:33.")
ln(8, "The other way, the last train from West Kowloon to Guangzhou South leaves at 10:37 pm.",
   "反方向，西九龍去廣州南嘅尾班車晚上10:37開。",
   {'k': 'num', 'num': '10:37', 'unit': 'PM', 'en': 'Last train to Guangzhou South', 'zh': '去廣州南尾班車', 'icon': 'train'}, src=['tt'])
ln(8, "Timetables change, so check 12306 or the MTR app on the day.", "時間表會變，出發當日記得喺12306或港鐵App再查。",
   {'k': 'steps', 'items': [("Timetables change", "時間表會變", 'cal'), ("Check 12306", "查12306", 'phone'), ("Or the MTR app", "或者港鐵App", 'phone')], 'hi': 1},
   say="Timetables change, so check 1 2 3 0 6, or the MTR app, on the day.", src=['td'])
ln(8, "10:33 pm, West Kowloon. With the 251 dollar ticket home and 11 more on the MTR, Kit has spent 928.", "晚上10:33，西九龍。加埋251元回程車票，再搭港鐵11元，阿Kit總共使咗928元。",
   {'k': 'kit', 'set': 'home', 'pose': 'sleep', 'night': True, 'tag': ("Spent HK$928", "已用928元")}, hud={'clock': '22:33', 'spend': 928}, src=['tt', 'fare', 'mtrfare'])

# ---------------- 9 bill ----------------
ln(9, "Chapter 9: the bill.", "第9章：埋單。", {'k': 'chap'}, pause=0.4)
ln(9, "First, the ticket trick: the fare chart lists selected trips with lower fares.",
   "先講平票秘技：票價表有啲特選車次，票價平啲。",
   {'k': 'steps', 'items': [("Open the fare chart", "睇票價表", 'phone'), ("Find selected trips", "搵特選車次", 'tick'), ("Pay less", "平啲", 'coin')], 'hi': 1}, src=['fare2'])
ln(9, "For example, the 1:20 pm train from Guangzhou South is 218 dollars instead of 251.",
   "例如下晝1:20由廣州南開嗰班，218元，唔使251元。",
   {'k': 'num', 'num': 'HK$218', 'unit': '1:20 PM', 'en': 'Instead of HK$251', 'zh': '唔使251元', 'icon': 'ticket'}, src=['fare2'])
ln(9, "That saves 33 dollars, if you can head home early.", "早走得嘅話，慳33元。",
   {'k': 'num', 'num': 'HK$33', 'unit': 'SAVED', 'en': 'If you leave early', 'zh': '早走就慳到', 'icon': 'coin'}, src=['fare2'])
ln(9, "Kit's day: MTR 22 dollars, trains 502, metro 23, sights 188, food 193.",
   "阿Kit成日：港鐵22元、高鐵502元、地鐵23元、景點188元、食193元。",
   {'k': 'bill', 'total': False})
ln(9, "Total: 928 dollars. Budget: 1,000. Kit has 72 dollars left.", "總數928元，預算1,000元，仲剩72元。",
   {'k': 'bill', 'total': True}, hud={'spend': 928})
ln(9, "The return train alone is 502 dollars, so budget for that first.", "單係來回高鐵已經502元，記得先預呢筆。",
   {'k': 'num', 'num': 'HK$502', 'unit': 'RETURN', 'en': 'Train there and back', 'zh': '來回高鐵', 'icon': 'train'}, src=['fare'])
ln(9, "Food prices are typical ranges, and fares change monthly. All prices were checked in December 2026.",
   "食物價錢係一般範圍，車費每月調整。所有價錢喺2026年12月核實。",
   {'k': 'steps', 'items': [("Food: typical ranges", "食物：一般範圍", 'tick'), ("Fares change monthly", "車費每月調整", 'cal'), ("Checked December 2026", "2026年12月核實", 'tick')], 'hi': 2})
ln(9, "Follow HK Unlocked for a new deep dive every Wednesday.", "追蹤HK Unlocked，逢星期三新一集。",
   {'k': 'end', 'phase': 0})
ln(9, "Next week: the Star Ferry. It survived a war, riots and a pandemic. How?", "下星期：天星小輪。佢捱過戰爭、暴動同疫情，點做到？",
   {'k': 'end', 'phase': 1}, src=['scmp'])
ln(9, "See you on board.", "船上見。", {'k': 'end', 'phase': 2}, pause=1.2)

BILL = [("MTR", "港鐵", 22), ("High-speed trains", "高鐵", 502), ("Guangzhou metro", "廣州地鐵", 23), ("Sights", "景點", 188), ("Food", "食", 193)]

SOURCES = {
    'tt': ("MTR High Speed Rail short-haul timetable (re-check the 28 Dec 2026 timetable)", "https://www.highspeed.mtr.com.hk/en/ticket/timetable.html"),
    'grs1': ("Government Records Service: KCR British Section", "https://www.grs.gov.hk/ws/online/KCR/en/sec1/subsec-3.html"),
    'grs2': ("Government Records Service: through trains resume 1979", "https://www.grs.gov.hk/ws/online/KCR/en/sec2/subsec-3.html"),
    'kcrc': ("KCRC: History", "https://www.kcrc.com/en/about-kcrc/history.html"),
    'amo': ("Antiquities and Monuments Office: Former Kowloon-Canton Railway Clock Tower", "https://www.amo.gov.hk/filemanager/amo/common/download-area/pamphlet/clock_tower.pdf"),
    'cso': ("Chief Secretary's blog, Aug 2018: West Kowloon Station", "https://www.cso.gov.hk/eng/blog/blog20180819.htm"),
    'hyd': ("Highways Department: Express Rail Link", "https://www.hyd.gov.hk/en/our_projects/railway_projects/xrl/index.html"),
    'news18': ("news.gov.hk, 23 Sep 2018: high-speed rail opens", "https://www.news.gov.hk/chi/2018/09/20180923/20180923_120722_847.html"),
    'tlb15': ("Government press release, 30 Nov 2015: XRL cost and target", "https://www.info.gov.hk/gia/general/201511/30/P201511300705.htm"),
    'coloc': ("news.gov.hk, 4 Sep 2018: co-location ordinance in operation", "https://www.news.gov.hk/eng/2018/09/20180904/20180904_000945_424.html"),
    'tlb23': ("Transport and Logistics Bureau, 11 Jan 2023: HSR resumes 15 Jan 2023", "https://www.tlb.gov.hk/eng/psp/pressreleases/transport/2023/20230111e.html"),
    'immd': ("Immigration Department Annual Report 2024: through-train ports closed 31 Jul 2024", "https://www.immd.gov.hk/publications/a_report_2024/en/chapter3.html"),
    'fare': ("MTR HSR HKD fare chart", "https://www.highspeed.mtr.com.hk/res/pdf/hkd-implemented-fare-chart.pdf"),
    'fare2': ("MTR HSR HKD fare chart for trains from 28 Dec 2026 (selected trips)", "https://www.highspeed.mtr.com.hk/res/pdf/hkd-implemented-fare-chart-new.pdf"),
    'farerule': ("MTR HSR: fares", "https://www.highspeed.mtr.com.hk/tc/ticket/fare.html"),
    'td': ("Transport Department special traffic news: new HSR timetable from 28 Dec 2026", "https://www.td.gov.hk/en/special_news/spnews.htm"),
    'process': ("MTR HSR: departure procedures", "https://www.highspeed.mtr.com.hk/en/guide/process-departure.html"),
    'mtrfare': ("MTR fare Sha Tin to Austin", "https://hkutilitymap.com/mtr-fare/sha-tin"),
    'gzs': ("China for Travelers: Guangzhou South station guide", "https://chinafortravelers.com/guides/guangzhou-south-railway-station/"),
    'gzcard': ("Guangzhou government: foreign bank cards on the metro", "https://www.gz.gov.cn/zwfw/zxfw/jtfw/content/post_10478194.html"),
    'gzfare': ("Guangzhou government: metro fare rules", "https://www.gz.gov.cn/ysgz/xwdt/ysdt/content/post_10395574.html"),
    'fx': ("Exchange rate: 1 CNY = 1.1685 HKD on 19 Dec 2026, rounded to 1.17", "https://www.exchange-rates.org/converter/cny-hkd"),
    'taotao': ("Tao Tao Ju official history (founded 1880)", "https://www.taotaoju1880.com/about/"),
    'nm': ("Northern Metropolis map: Western Rail Link about 15 minutes", "https://www.nm.gov.hk/en/map"),
    'bjl': ("Yuexiu District: Beijing Road ancient road ruins", "https://www.beijinglu.yuexiu.gov.cn/bjl/pc_bjl/lydl_bjl/jd_bjl/qnsy_bjl/20181116/detail-208456.shtml"),
    'chen': ("China Paths: Chen Clan Ancestral Hall guide", "https://chinapaths.com/attractions/guangzhou-chen-clan-guide"),
    'shamian': ("Trip.com: Shamian Island guide", "https://www.trip.com/guide/attraction/shamian-island.html"),
    'tower': ("Canton Tower tickets", "https://canton-tower.org/tickets/"),
    'food1': ("Go China Quest: Guangzhou food guide", "https://gochinaquest.com/guangzhou-food-guide/"),
    'food2': ("Trip.com: what to eat in Guangzhou", "https://ph.trip.com/guide/food/what-to-eat-in-guangzhou.html"),
    'nia': ("National Immigration Administration: West Kowloon added for 240-hour transit", "https://en.nia.gov.cn/n147413/c178106/content.html"),
    'mtr26a': ("MTR press release, Jan 2026: 110 destinations", "https://www.mtr.com.hk/archive/corporate/en/press_release/PR-26-007-E.pdf"),
    'mtr26b': ("MTR press release, 14 Dec 2026: 135 destinations from 28 Dec", "https://www.mtr.com.hk/archive/corporate/en/press_release/PR-26-082-E.pdf"),
    'gia': ("Government: railway project schedule (Kwu Tung 2027, Hung Shui Kiu 2030)", "https://gia.info.gov.hk/general/202605/27/P2026052700217_544236_1_1779853100949.pdf"),
    'nol': ("Government, 10 Nov 2026: Northern Link by 2034 or earlier", "https://www.info.gov.hk/gia/general/202611/10/P2026111000476.htm"),
    'hswrl': ("Highways Department: Hong Kong-Shenzhen Western Rail Link", "https://www.hyd.gov.hk/en/our_projects/railway_projects/hswrl/index.html"),
    'ktt': ("MTR Station Rail Voyage: double-deck through train, 1998", "https://stationrailvoyageinfo.mtr.com.hk/en/next-station-memories"),
    'merger': ("Government press release, 2 Dec 2007: rail merger", "https://www.info.gov.hk/gia/general/200712/02/P200711300286.htm"),
    'sleeper': ("news.gov.hk, 15 Jun 2024: sleeper trains to Beijing and Shanghai", "https://www.news.gov.hk/eng/2024/06/20240615/20240615_192851_305.html"),
    'scmp': ("SCMP: how the Star Ferry stayed afloat", "https://www.scmp.com/news/hong-kong/society/article/3319682/war-covid-19-how-hong-kongs-star-ferry-stayed-afloat-last-127-years"),
}

# ---------------- fact-pops (one at least every 35 s) and story flags ----------------
_POPS = {
    "Will Kit make it?": ("This line opened in 1910", "呢條鐵路1910年通車"),
    "Work started in 1905.": ("Tunnel workers also fought malaria", "隧道工人仲要對抗瘧疾"),
    "In 1916, the grand terminus": ("The clock tower still stands", "鐘樓今日仲喺度"),
    "In 1949, through trains": ("Almost 30 years with no through trains", "差唔多30年冇直通車"),
    "In 2007, the KCR": ("KCR + MTR: merged in 2007", "九鐵 + 港鐵：2007年合併"),
    "It also brought co-location": ("Both border checks, one place", "一地兩檢"),
    "Second class to Guangzhou South": ("First class: HK$402", "一等座：402港元"),
    "Children pay 126": ("Child fare: about half", "小童：大約半價"),
    "8:15 am. Kit arrives": ("Arrive about 50 minutes early", "提早大約50分鐘到"),
    "Normally it all takes": ("Holidays: allow 2 hours", "假期：預2個鐘"),
    "Guangzhou South is a giant": ("Far south of the city centre", "離市中心好遠"),
    "Line 2 to Gongyuanqian": ("With the walk: 50 minutes", "連行路：50分鐘"),
    "Stop 1, at 11 am": ("Roads from the Tang dynasty on", "由唐朝開始嘅路面"),
    "Stop 3, at 3:30 pm": ("British and French concession", "英法租界"),
    "Higher decks cost more": ("Top deck ticket: up to ¥398", "最高層：398元"),
    "Guangzhou is the home": ("Cantonese cooking starts here", "粵菜嘅老家"),
    "Dim sum: plan on": ("Dim sum: ¥60 to 120 a person", "點心：每人60至120元"),
    "Running total: 666": ("666: a lucky number", "六六大順"),
    "Since 5 November 2025": ("240-hour visa-free transit", "240小時過境免簽"),
    "New from 28 December": ("New: direct train to Qingdao", "新：直達青島"),
    "And a rail link from Hung Shui Kiu": ("Qianhai link: target 2035", "前海鐵路：目標2035年"),
    "Mistake 3:": ("Allow about 50 minutes", "預大約50分鐘"),
    "On this timetable, the last train back": ("Last train back: G6587", "尾班車：G6587"),
    "10:33 pm, West Kowloon.": ("Home at 10:33 pm", "晚上10:33到家"),
    "For example, the 1:20 pm": ("Save HK$33", "慳33元"),
    "The return train alone": ("Book the train first", "先買火車票"),
}
_SRC = {
    "Will Kit make it?": ['kcrc'],
    "So your 2030s day trip": ['nm', 'hswrl'],
    "Food prices are typical ranges": ['food1', 'food2', 'fare'],
}
_STORY = ("Spoiler: at 9:10 pm", "Halfway there.", "4 stops, all on the metro", "Kit takes 1 more photo", "Yes, Mum. 3 times")
for _l in L:
    for _k, _p in _POPS.items():
        if _l['en'].startswith(_k): _l['pop'] = _p
    for _k, _s in _SRC.items():
        if _l['en'].startswith(_k) and not _l.get('src'): _l['src'] = _s
    if _l['en'].startswith(_STORY): _l['story'] = True
