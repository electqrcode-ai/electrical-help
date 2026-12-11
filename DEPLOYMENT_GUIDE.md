# E&I Helpline - 24/7 Cloud Deployment Guide (100% Free)

આ ગાઈડ મુજબ તમે તમારા ટેલિગ્રામ ચેટબોટને Render અથવા Railway પર 24/7 કાયમ માટે ફ્રીમાં ચલાવી શકો છો.

---

## 📌 સ્ટેપ ૧: Telegram Bot Token મેળવો (ફક્ત ૧ મિનિટ)
1. ટેલિગ્રામ એપમાં સર્ચ કરો: **@BotFather**
2. તેને `/start` મોકલો અને પછી `/newbot` કમાન્ડ આપો.
3. બોટનું નામ આપો (દા.ત. `EI Helpline Bot`) અને યુઝરનેમ આપો (દા.ત. `ei_helpline_bot`).
4. BotFather તમને એક **API Token** આપશે (જેમ કે: `7123456789:ABCDefghijk...`). તેને કોપી કરી રાખો.

---

## 📌 સ્ટેપ ૨: Google Drive Folder ID મેળવો
1. તમારા Google Drive માં ફાઇલો વાળું ફોલ્ડર ખોલો.
2. ઉપર બ્રાઉઝર એડ્રેસ બારમાંથી URL જુઓ:
   `https://drive.google.com/drive/folders/1aBcDeFgHiJkLmNoPqRsTuVwXyZ`
3. `folders/` પછીનો જે ભાગ છે તે તમારી **GOOGLE_DRIVE_FOLDER_ID** છે.
4. ફોલ્ડરના Share ઓપ્શનમાં જઈને **"Anyone with the link can view"** કરી દો જેથી બોટ ફાઇલો વાંચી શકે.

---

## 📌 સ્ટેપ ૩: Render પર 24/7 ફ્રી હોસ્ટિંગ સેટઅપ
1. [Render.com](https://render.com) પર જાઓ અને ફ્રી સાઇન-અપ કરો (GitHub અથવા Google એકાઉન્ટથી).
2. **New +** બટન પર ક્લિક કરીને **Web Service** પસંદ કરો.
3. તમારી GitHub રિપોઝીટરી કનેક્ટ કરો (અથવા `ei-helpline` પ્રોજેક્ટ પસંદ કરો).
4. Render આપોઆપ `render.yaml` ડિટેક્ટ કરી લેશે, અથવા નીચે મુજબ સેટ કરો:
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python bot.py`
   - **Plan:** `Free ($0/month)`
5. **Environment Variables** ટેબમાં નીચેના વેરીએબલ્સ ઉમેરો:
   - `TELEGRAM_BOT_TOKEN` = તમારા BotFather નું ટોકન
   - `TELEGRAM_WEBHOOK_SECRET` = webhook માટેનો random secret token
   - `GOOGLE_DRIVE_API_KEY` = Google Cloud Consoleમાં બનાવેલી અને ફક્ત Google Drive API માટે મર્યાદિત key
   - `APP_PASSWORD` = website અને bot માટેનો shared password
   - `TELEGRAM_ADMIN_IDS` = adminના Telegram numeric user IDs (comma-separated)
   - `GOOGLE_DRIVE_FOLDER_ID` = optional override; default ID `config.json`માંથી લેવાય છે
6. **Deploy Web Service** પર ક્લિક કરો. આ જ service Telegram bot અને browser website બંને ચલાવશે.
7. Render URL ખોલતાં password-protected browser website દેખાશે; `/health` health check endpoint છે.
8. GitHubમાં `main` branch push થતાં Render નવી commit auto-deploy કરશે (`render.yaml`માં `autoDeploy: true`).

---

## 📌 સ્ટેપ ૪: UptimeRobot વડે 24/7 અનલિમિટેડ એક્ટિવ રાખો (સ્લીપ ન થાય તે માટે)
1. [UptimeRobot.com](https://uptimerobot.com) પર ફ્રી સાઇન-અપ કરો.
2. **Add New Monitor** પર ક્લિક કરો:
   - **Monitor Type:** `HTTP(s)`
   - **Friendly Name:** `EI Helpline Bot`
   - **URL:** Render ની URL (દા.ત. `https://ei-helpline-bot.onrender.com/`)
   - **Monitoring Interval:** `5 minutes`
3. **Create Monitor** પર ક્લિક કરો.
4. હવે UptimeRobot દર ૫ મિનિટે બોટને પિંગ કરશે, જેથી Render નો ફ્રી સર્વર ક્યારેય ઊંઘશે (sleep) નહીં અને બોટ **૨૪ કલાક, ૩૬૫ દિવસ અનલિમિટેડ ફ્રીમાં લાઈવ રહેશે**!
