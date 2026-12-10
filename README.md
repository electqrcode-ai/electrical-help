# E&I Helpline - Telegram Chatbot (Browser Simulator & Testing)

આ પ્રોજેક્ટ **E&I Helpline** માટે બનાવવામાં આવેલ છે, જેમાં ટેલિગ્રામ બોટ જેવો જ ઇન્ટરફેસ બ્રાઉઝરમાં લાઈવ ટેસ્ટ કરી શકાય છે.

---

## 📁 ફોલ્ડર સ્ટ્રક્ચર (Folder Structure)

- `storage_files/`: આ ફોલ્ડરમાં તમારી બધી ફાઇલો મુકવાની રહેશે. ફાઇલનું નામ `AA_BB_CC_DD_FileName.ext` ફોર્મેટમાં હોવું જોઈએ.
- `config.json`: બિન-સંવેદનશીલ એપ્લિકેશન સેટિંગ્સ.
- `index.html`: ટેલિગ્રામ વેબ સિમ્યુલેટર UI.
- `start_test_server.ps1`: લોકલ પાવરશેલ વેબ સર્વર જે `storage_files` ને લાઈવ સ્કેન કરે છે.
- `start_browser_test.bat`: ડબલ ક્લિક કરીને સર્વર શરૂ કરવા માટેની બેચ ફાઇલ.

---

## 🚀 કેવી રીતે ટેસ્ટ કરવું (How to Test)

1. સર્વર URL: **http://localhost:8085**
2. બ્રાઉઝરમાં બોટ આપમેળે ખુલશે અને કુલ ઉપલબ્ધ ફાઇલોની સંખ્યા બતાવશે.
3. **લેવલ 1 (AA)** પસંદ કરો -> **લેવલ 2 (BB)** -> **લેવલ 3 (CC)** -> ફાઇલો બતાવશે.
4. જો 3 થી વધુ ફાઇલો હશે, તો આપમેળે **`Next ➡️`** અને **`⬅️ Previous`** બટન દેખાશે (પેજીનેશન).
5. કોઈપણ ફાઇલ પર ક્લિક કરવાથી તે તરત ઓપન / ડાઉનલોડ થશે.
6. **`📂 Folder`** વડે કમ્પ્યુટરનું ફોલ્ડર પસંદ કરી શકાય છે. Headerમાં હાલનો source દેખાશે; સ્થાનિક ફોલ્ડર previewમાંથી પાછા Drive પર જવા એ જ બટન દબાવો.

---

## 🌐 Render પર Website અને Telegram Bot

એક જ Render Web Service બંને ચલાવે છે:

- `/` પર browser simulator ખૂલે છે.
- `/api/files` Google Driveમાંથી નવી file list આપે છે; browserમાં Driveની API key મોકલાતી નથી.
- `/health` service health check માટે છે.
- Telegram bot એ જ serviceમાં polling કરે છે.

Renderમાં આ GitHub repositoryનો `main` branch connect કરો અને environment variables `TELEGRAM_BOT_TOKEN`, `GOOGLE_DRIVE_FOLDER_ID`, તથા `GOOGLE_DRIVE_API_KEY` સેટ રાખો. `render.yaml`માં `autoDeploy: true` હોવાથી `main` પર push થયેલા નવા commits deploy શરૂ કરે છે. Browserમાં ફાઇલ ખોલવા માટે Drive folder/file permissions viewer access આપે તેવી હોવી જોઈએ.

---

એડમિન મોડ હાલમાં સક્રિય નથી. કોઈ પાસકોડ કે API key દસ્તાવેજોમાં ન રાખો.

---

## 🔄 લાઈવ ટેસ્ટિંગ (Live File Renaming & Adding)

1. `storage_files/` ફોલ્ડરમાં નવી ફાઇલ ઉમેરો અથવા જૂની ફાઇલનું નામ બદલો.
2. બ્રાઉઝરમાં ઉપર આપેલા **🔄 રિફ્રેશ** બટન પર ક્લિક કરો.
3. બોટ તરત જ અપડેટેડ ફાઇલ કાઉન્ટ અને નવું નામ ઓળખી લેશે!
