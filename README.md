# E&I Helpline - Telegram Bot and Website

આ પ્રોજેક્ટ **E&I Helpline** માટે Telegram bot અને password-protected browser website ચલાવે છે. બંને Google Driveમાંથી ફાઇલો શોધે છે.

---

## 📁 ફોલ્ડર સ્ટ્રક્ચર (Folder Structure)

- `config.json`: બિન-સંવેદનશીલ એપ્લિકેશન સેટિંગ્સ.
- `index.html`: browser website interface.
- `bot.py`: Telegram bot, website API અને Google Drive integration.

---

## 🌐 Render પર Website અને Telegram Bot

એક જ Render Web Service બંને ચલાવે છે:

- `/` પર browser website ખૂલે છે.
- `/api/files` Google Driveમાંથી નવી file list આપે છે; browserમાં Driveની API key મોકલાતી નથી.
- `/health` service health check માટે છે.
- Telegram bot એ જ serviceમાં Telegram webhook મારફતે updates મેળવે છે.

Renderમાં આ GitHub repositoryનો `main` branch connect કરો અને environment variables `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `GOOGLE_DRIVE_API_KEY`, `APP_PASSWORD`, તથા `TELEGRAM_ADMIN_IDS` સેટ રાખો. Google Drive folder ID `config.json`માંથી લેવાય છે; જરૂર હોય તો `GOOGLE_DRIVE_FOLDER_ID` environment variableથી તેને override કરી શકાય છે. `TELEGRAM_ADMIN_IDS`માં Telegramના admin user ID comma-separated આપો. `APP_PASSWORD` પ્રથમ deployment માટેનો shared પાસવર્ડ છે; Telegramમાં બદલી દીધા પછી નવો પાસવર્ડ `security_state.json`માં રહેશે. Renderમાં redeploy પછી પણ આ ફાઇલ જળવાઈ રહે તે માટે persistent disk જોડો અને `SECURITY_FILE`ને તે diskના mount path પર મૂકો, અથવા redeploy પછી નવીનતમ પાસવર્ડ ફરી `APP_PASSWORD`માં સેટ કરો. `render.yaml`માં `autoDeploy: true` હોવાથી `main` પર push થયેલા નવા commits deploy શરૂ કરે છે. Browserમાં ફાઇલ ખોલવા માટે Drive folder/file permissions viewer access આપે તેવી હોવી જોઈએ.

---

Website અને Telegram search ખોલતાં shared પાસવર્ડ માંગે છે. Admin Telegramમાં `/changepassword`થી પાસવર્ડ બદલી શકે છે. પહેલાં `/setuprecovery` ચલાવી બે security questions અને answers ગોઠવો; પાસવર્ડ ભૂલી જાય તો `/forgotpassword`થી જવાબો આપીને નવો પાસવર્ડ ગોઠવી શકાય છે. સુરક્ષા માટે `TELEGRAM_ADMIN_IDS`માં માત્ર વિશ્વસનીય admin IDs રાખો. કોઈ પાસકોડ કે API key દસ્તાવેજોમાં ન રાખો.

---

## 🔄 Google Driveમાં ફાઇલો અપડેટ કરવી

1. ફાઇલનું નામ search format પ્રમાણે રાખો અને Google Drive folderમાં upload કરો.
2. Websiteમાં **Clear** દબાવો અથવા Telegramમાં `/start` મોકલો.
3. બોટ search વખતે Driveમાંથી નવી file list મેળવે છે.
