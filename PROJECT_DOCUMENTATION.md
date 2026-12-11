# 📘 E&I Helpline - સંપૂર્ણ પ્રોજેક્ટ દસ્તાવેજ (Project Documentation)

આ દસ્તાવેજમાં **E&I Helpline Telegram Chatbot** ની તમામ વિગતો, ટેકનોલોજી, આર્કિટેક્ચર, સેટઅપ અને મેન્ટેનન્સની સંપૂર્ણ માહિતી સરળ ગુજરાતીમાં આપવામાં આવી છે.

---

## 📌 ૧. પ્રોજેક્ટ પરિચય (Project Overview)
- **પ્રોજેક્ટનું નામ:** E&I Helpline Telegram Chatbot & Web Simulator
- **હેતુ:** ઇલેક્ટ્રિકલ અને ઇન્સ્ટ્રુમેન્ટેશન (E&I) ડિપાર્ટમેન્ટના એન્જિનિયરો અને ટેકનિશિયનો માટે મશીન સ્પષ્ટીકરણો (SPM, KW, RPM વગેરે) મુજબ જરૂરી PDF મેન્યુઅલ અને ટેકનિકલ ડોક્યુમેન્ટ્સ Telegram દ્વારા ૨૪/૭ તાત્કાલિક ઉપલબ્ધ કરાવવા.
- **ટેલિગ્રામ બોટ:** `@EIHELP_BOT` (E&I HELP LINE)
- **એડમિન / ઓનર Telegram Chat ID:** `9070752924` (Alpesh Patel)
- **ક્લાઉડ હોસ્ટિંગ:** Render.com (૨૪/૭ ફ્રી સર્વર)

---

## ⚙️ ૨. વપરાયેલી ટેકનોલોજી (Tech Stack)
| સાધન / લાઈબ્રેરી | ઉપયોગ |
|---|---|
| **Python 3.10+** | મુખ્ય પ્રોગ્રામિંગ લેંગ્વેજ |
| **python-telegram-bot (v22+)** | Telegram Bot API હેન્ડલિંગ, મેનૂ બટન્સ, યુઝર ચેટ |
| **Google Drive API (v3)** | Google Drive માંથી PDF ફાઇલો ઓટોમેટિક ફેચ અને ડાઉનલોડ કરવા |
| **aiohttp** | એક જ સર્વિસમાં browser UI (`/`), Google Drive file list API (`/api/files`) અને health check (`/health`) |
| **Render.com** | ક્લાઉડ વેબ સર્વિસ હોસ્ટિંગ (Free Tier) |
| **UptimeRobot** | ૨૪ કલાક સર્વરને એક્ટિવ રાખવા માટે દર ૫ મિનિટે પિંગ મોનિટરિંગ |
| **GitHub** | વર્ઝન કંટ્રોલ અને ઓટોમેટિક ડેપ્લોયમેન્ટ સોર્સ |

---

## 🔍 ૩. ફાઇલ નેમિંગ ફોર્મેટ અને સર્ચિંગ નિયમ (File Naming & Search Logic)

### ફાઇલ નામનું ફોર્મેટ:
બધી ફાઇલો (PDF, PNG, JPG, DOC, XLSX, MP4 વગેરે) નું નામ નીચે મુજબના **૭ ભાગમાં** અંડરસ્કોર (`_`) થી અલગ પડેલું હોવું જોઈએ:
```text
[SPM]_[KW]_[RPM]_[FR]_[MT]_[MAKE]_[APPLICATION].pdf
```

### ૮ સર્ચ ઓપ્શન્સ:
1. **SPM / SR. NO.** = મશીન / સીરીયલ નંબર (દા.ત. `AA`, `MM`, `101`)
2. **KW** = કિલોવોટ / પાવર (દા.ત. `BB`, `SS`, `15`)
3. **RPM** = સ્પીડ (દા.ત. `1440`, `CC`)
4. **FRAME SIZE** = ફ્રેમ સાઈઝ (દા.ત. `DD`, `160M`)
5. **MOUNTING** = માઉન્ટિંગ (દા.ત. `EE`, `B3`)
6. **MAKE** = કંપની / ઉત્પાદક (દા.ત. `SIEMENS`, `ABB`, `01`)
7. **APPLICATION** = એપ્લિકેશન (મોટરનો ઉપયોગ, દા.ત. `PUMP`, `FAN`, `CONV`)
8. **ALL SEARCH FILE** = બધા ૭ ફિલ્ટરમાં ક્રમ મુજબ પ્રાયોરિટી સર્ચ (પહેલા `SPM`, પછી `KW`, `RPM`, `FRAME SIZE`, `MOUNTING`, `MAKE`, અને છેલ્લે `APPLICATION` મુજબ પરિણામો ગોઠવે છે)

### સર્ચિંગ નિયમો:
- યુઝર જે બટન સિલેક્ટ કરે (દા.ત. SPM), બોટ ફક્ત તે જ સેગમેન્ટમાં ટાઈપ કરેલો શબ્દ શોધે છે.
- જો ફાઇલ મળી આવે, તો યુઝરને તેનું લિસ્ટ અને ડાઉનલોડ બટન મળે છે (મહત્તમ ૨ ફાઇલ પ્રતિ પેજ - Pagination).
- જો ફાઇલ ન મળે, તો સીધો ટૂંકો મેસેજ આપે છે: **`Not available file`**.
- જો કોઈ પેરામીટર લાગુ ન પડતો હોય અને ત્યાં `00` લખેલું હોય, તો પણ બાકીના સાચા પેરામીટર વડે ફાઇલ આસાનીથી સર્ચ થઈ શકે છે.

---

## ☁️ ૪. Google Drive API ઇન્ટિગ્રેશન
બોટ સીધો જ Google Drive સાથે જોડાયેલો છે, જેથી લોકલ ફાઇલો અપલોડ કર્યા વગર માત્ર ડ્રાઇવમાં ફાઇલ મુકતાં જ બોટ તેને મેળવી લે છે.

- **Google Drive Folder ID:** `1q2UOGNsyeRvtsjA_KaCqibYtw2TqFgSy`
- **Google Drive API Key:** સુરક્ષા માટે અહીં સંગ્રહિત નથી; Renderમાં `GOOGLE_DRIVE_API_KEY` environment variable તરીકે સેટ કરો.
- **પરમિશન:** ગૂગલ ડ્રાઇવ ફોલ્ડરને **"Anyone with the link can view"** (Viewer) સેટ કરવામાં આવ્યું છે જેથી બોટ તેને રીડ કરી શકે.
- **રીઅલ-ટાઇમ ફેચિંગ (Real-Time Sync):** બોટ દરેક સર્ચ વખતે સીધું Google Drive API (`pageSize=1000`) માંથી તાજું ફાઇલ લિસ્ટ લાવે છે (કોઈ ૬૦-સેકન્ડની રાહ જોયા વગર), જેથી ડ્રાઇવમાં નવી ફાઇલ ઉમેરતાં કે રીનેમ કરતાં જ તરત સર્ચમાં મળી જાય છે.
- **Browser website:** Render પર `/` ખોલવાથી simulator આવે છે અને `/api/files` backend દ્વારા Driveની તાજી file list આપે છે. API key ફક્ત Render environmentમાં રહે છે; browser સુધી મોકલાતી નથી. Browserમાં ફાઇલ ખોલવા માટે Google Drive viewer link વપરાય છે.

---

## 🌐 ૫. Render ક્લાઉડ સેટઅપ અને Environment Variables
Render પર **Web Service** તરીકે ડેપ્લોય કરવામાં આવેલ છે:
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `python bot.py`
- **Website:** એ જ serviceનું root URL (`/`); અલગ static service જરૂરી નથી.
- **Auto deploy:** `render.yaml`નું `autoDeploy: true` `main` branchની નવી commits deploy કરે છે.

### જરૂરી Environment Variables:
| Variable Name | Value / વિગત |
|---|---|
| `TELEGRAM_BOT_TOKEN` | BotFather માંથી મળેલો અસલ API ટોકન |
| `TELEGRAM_WEBHOOK_SECRET` | Telegram webhook માટેનો random secret |
| `GOOGLE_DRIVE_FOLDER_ID` | Optional override for the default folder ID in `config.json` |
| `GOOGLE_DRIVE_API_KEY` | Google Cloud Consoleમાંથી બનાવેલી key; તેને secret environment variableમાં રાખો. |
| `APP_PASSWORD` | Website અને Telegram bot માટેનો શરૂઆતનો shared password |
| `TELEGRAM_ADMIN_IDS` | Password બદલવા અથવા recover કરવા મંજૂર adminના Telegram user IDs |
| `PORT` | `10000` |

---

## ⏰ ૬. ૨૪/૭ કાયમી ચાલુ રાખવા માટેનું સેટઅપ (UptimeRobot)
Render નું ફ્રી સર્વર ૧૫ મિનિટ સુધી વપરાશ ન હોય તો સ્લીપ મોડમાં જાય છે. તેને કાયમ જાગતો રાખવા:
1. **[UptimeRobot.com](https://uptimerobot.com)** પર એકાઉન્ટ બનાવવું.
2. **Add Monitor:**
   - Type: `HTTP(s)`
   - Friendly Name: `EI Helpline Bot`
   - URL: Render ની પબ્લિક URL (જેમ કે `https://electrical-help-xxxx.onrender.com/health`)
   - Interval: `5 minutes`
3. આનાથી Render ક્યારેય સ્લીપ નહીં થાય અને કમ્પ્યુટર બંધ હોય તો પણ બોટ કાયમ લાઈવ રહેશે.

---

## 📁 ૭. પ્રોજેક્ટ ફાઇલ સ્ટ્રક્ચર (Project Directory)
```text
ei-helpline/
├── bot.py                  # મુખ્ય ટેલિગ્રામ બોટ અને ડ્રાઇવ API લોજિક
├── config.json             # page size, search options, file types અને default Drive folder ID (સિક્રેટ્સ નહીં)
├── requirements.txt        # પાઇથોન લાઈબ્રેરીઓ (python-telegram-bot, aiohttp, google-api)
├── render.yaml             # Render ઓટો-ડેપ્લોય બ્લુપ્રિન્ટ
├── index.html              # લોકલ બ્રાઉઝર ટેસ્ટ સિમ્યુલેટર
├── start_test_server.ps1   # લોકલ પાવરશેલ ટેસ્ટ વેબ સર્વર
├── start_browser_test.bat  # ૧-ક્લિક લોકલ ટેસ્ટ લોન્ચર
├── storage_files/          # લોકલ ઓફલાઇન સેમ્પલ PDF ફાઇલો
└── PROJECT_DOCUMENTATION.md# આ સંપૂર્ણ માર્ગદર્શિકા દસ્તાવેજ
```

---

## 🛠️ ૮. નવી ફાઇલ ઉમેરવાની સરળ રીત (Maintenance Guide)
ભવિષ્યમાં જ્યારે પણ નવી PDF ફાઇલ બોટમાં ઉમેરવી હોય:
1. તમારી ફાઇલનું નામ ફોર્મેટ મુજબ રાખો:
   દા.ત. **`SPM_KW_RPM_FR_MT_MAKE_APPLICATION.pdf`** (અથવા `.png`, `.jpg`, `.xlsx` વગેરે)
2. તે ફાઇલને તમારા **Google Drive ના ફોલ્ડર**માં અપલોડ કરી દો.
3. બસ! ૨ મિનિટમાં બોટ આપોઆપ તે ફાઇલને સર્ચમાં બતાવવાનું શરૂ કરી દેશે. કોઈ કોડ કે સર્વર બદલવાની જરૂર નથી.
