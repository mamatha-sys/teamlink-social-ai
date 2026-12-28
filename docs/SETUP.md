# మీ Windows computer లో run చేయడం

Docker, BIOS మార్పులు అవసరం లేదు. మొదటిసారి సుమారు 20 నిమిషాలు. API keys లేకపోయినా నడుస్తుంది; అప్పుడు AI రాసేవి MOCK (నమూనా) గా కనిపిస్తాయి.

కావాల్సినవి: Windows 10 లేదా Windows 11 (64-bit), 8 GB RAM, సుమారు 7 GB ఖాళీ స్థలం, internet.

## 1. Code folder సిద్ధం చేయండి

1. ZIP file మీద right-click, **Extract All…**, folder గా `C:\teamlink-social-ai` ఇవ్వండి.
2. ఆ folder లో `start.bat`, `stop.bat` నేరుగా కనిపించాలి.

## 2. Start చేయండి

1. `start.bat` double-click చేయండి. "Windows protected your PC" అని వస్తే **More info**, **Run anyway**.
2. మీ email అడుగుతుంది. Type చేసి Enter నొక్కండి.
3. మొదటిసారి కావాల్సిన programs download అవుతాయి (సుమారు 600 MB). **Ready** వచ్చే వరకు window close చేయకండి.
4. చివర **Ready** అని, మీ email, password కనిపిస్తాయి. Browser తనంతట తానే open అవుతుంది.
5. Sign in చేసి, ఎడమ menu లో **My account** open చేసి, **Change password** లో కొత్త password పెట్టండి (కనీసం 12 అక్షరాలు).

Password చూడటం మిస్ అయితే: folder లో `.env` file ని Notepad తో open చేయండి. `OWNER_PASSWORD=` పక్కన ఉంటుంది. మీరు password మార్చాక అది పనిచేయదు.

## 3. రోజూ

- Start: `start.bat`. Computer restart చేసిన ప్రతిసారీ run చేయాలి.
- **Ready** వచ్చాక ఆ window close చేయవచ్చు; app నడుస్తూనే ఉంటుంది.
- Stop: `stop.bat`. Data పోదు.
- Computer off లేదా sleep లో ఉంటే app ఆగుతుంది. ఆ సమయానికి ఉన్న posts వెళ్ళవు. 3 గంటల కంటే ఆలస్యమైతే app కొత్త time అడుగుతుంది.
- App: <http://localhost:3100>. Workflow history: <http://localhost:8233>.

## 4. కొత్త version వచ్చినప్పుడు

కొత్త ZIP ని **అదే folder** లోకి extract చేసి, **Replace the files** click చేసి, `start.bat` run చేయండి. మీ `.env`, data అలాగే ఉంటాయి. కొత్త settings ని `start.bat` తానే `.env` చివర చేరుస్తుంది.

## నిజమైన accounts connect చేయడం (సులభమైన పద్ధతి)

App లో **Connections** page open చేయండి. ప్రతి service దగ్గర **Connect** నొక్కితే "ఎలా తెచ్చుకోవాలి" steps, key పెట్టే boxes వస్తాయి. **Check and save** నొక్కండి. Restart అవసరం లేదు, `.env` edit చేయనక్కరలేదు. Keys encrypt అయి database లో ఉంటాయి; మళ్ళీ చూపించవు. Keys ని chat లో పంపకండి.

`.env` లోని `TOKEN_KEY` మారితే ఈ keys మళ్ళీ type చేయాలి. కింద 5 నుంచి 11 వరకు అదే పనిని `.env` తో చేసే పాత పద్ధతి; అది కూడా పనిచేస్తుంది.

## 5. నిజమైన Claude ని ON చేయడం (ఎప్పుడైనా)

Key లేకుండా strategy, calendar, posts నమూనా text తో వస్తాయి. నిజమైన plan కావాలంటే:

1. <https://platform.claude.com> లో account తెరిచి, **Billing** లో credit వేయండి. అక్కడ నెలవారీ spend limit కూడా పెట్టండి.
2. **API keys** → **Create key**. Key ని copy చేయండి. దాన్ని chat లో ఎక్కడా paste చేయకండి.
3. `C:\teamlink-social-ai\.env` ని Notepad తో open చేయండి.
4. `ANTHROPIC_API_KEY=` పక్కన key paste చేయండి. `LLM_PROVIDER=mock` ని `LLM_PROVIDER=anthropic` గా మార్చి save చేయండి.
5. `start.bat` run చేయండి. **Connections** page లో "Writing AI" పక్కన **Live** రావాలి.

## 6. Checking AI (Gemini) ని ON చేయడం (ఎప్పుడైనా)

Claude రాసినదాన్ని వేరే company AI (Gemini) check చేస్తుంది. ముందు పైన 5 చేయండి, తర్వాత:

1. <https://aistudio.google.com> లో sign in చేసి, **Get API key** → **Create API key**. Billing ON చేయండి.
   Free key వాడితే Google ఆ text ని తన products మెరుగుపరచడానికి వాడుకోవచ్చు.
2. `.env` లో `GEMINI_API_KEY=` పక్కన key paste చేసి, `REVIEW_LLM_PROVIDER=mock` ని
   `REVIEW_LLM_PROVIDER=gemini` గా మార్చి save చేయండి.
3. `start.bat` run చేయండి. **Connections** లో "Reviewing AI" పక్కన **Live** రావాలి.

## 7. ఒక post ని మొదటి నుంచి చివరి వరకు (test accounts తో)

Keys లేకుండానే మొత్తం పని చూడవచ్చు. నిజంగా ఎక్కడా post అవ్వదు.

1. **Accounts** → ప్రతి platform కి **Connect a test account**.
2. **Approvals** → ఒక post open చేసి, ఎరుపు points చూసి, **Approve the words**.
3. Picture లేదా video తయారవుతుంది. Video కి 10 నిమిషాలు లేదా ఎక్కువ పట్టవచ్చు.
4. Post మళ్ళీ **Approvals** లో వస్తుంది. చూసి **Approve the finished post**. ఎన్ని posts మీ కోసం ఉన్నాయో menu లో పసుపు number చూపిస్తుంది.
5. అదే page లో time ఇచ్చి **Schedule**. Time ఖాళీగా వదిలితే వెంటనే వెళ్తుంది.
6. **Schedule**, **Results**, **Costs** pages చూడండి. అన్ని posts ఒకేచోట **Content** లో, తేదీల ప్రకారం **Calendar** లో ఉంటాయి. అన్నీ ఆపాలంటే Schedule లో **Stop all publishing**.

## 8. నిజమైన pictures, voice, clips

ప్రతిదానికి: account తెరిచి, key తీసుకుని, `.env` లో పెట్టి, `start.bat` run చేయండి. ముందు 5, 6 చేయండి, ఎందుకంటే నమూనా text ఉన్న post నిజమైన account కి వెళ్ళదు.

| పని | Key ఎక్కడ | `.env` లో key | `.env` లో మార్చాల్సింది |
|---|---|---|---|
| Pictures (FLUX) | <https://dashboard.bfl.ai> | `BFL_API_KEY=` | `IMAGE_PROVIDER=bfl` |
| Voice (Sarvam) | <https://dashboard.sarvam.ai> | `SARVAM_API_KEY=` | `TTS_PROVIDER=sarvam` |
| Stock clips (Pexels, free) | <https://www.pexels.com/api> | `PEXELS_API_KEY=` | `STOCK_PROVIDER=pexels` |

Remotion (videos తయారు చేసే program) 3 మంది వరకు ఉన్న company కి free. ఎక్కువ మంది ఉంటే <https://www.remotion.pro> లో licence తీసుకుని `REMOTION_LICENSE_KEY=` లో పెట్టండి.

## 9. Cloudflare R2 (Instagram కి తప్పనిసరి)

Instagram మన file ని internet నుంచి తీసుకుంటుంది. అందుకే file మీ computer లో మాత్రమే ఉంటే సరిపోదు.

1. <https://dash.cloudflare.com> లో account తెరవండి. **R2 object storage** → **Create bucket**. Bucket ని public చేయకండి.
2. **Storage & databases** → **R2** → **Overview** → API Tokens పక్కన **Manage** → **Create Account API token**.
3. **Object Read & Write**, తర్వాత **Apply to specific buckets only** ఎంచుకుని మీ bucket ఇవ్వండి. **Create API Token**.
4. `.env` లో: `S3_ENDPOINT_URL=https://ACCOUNT_ID.r2.cloudflarestorage.com`, `S3_BUCKET=`, `S3_ACCESS_KEY_ID=`, `S3_SECRET_ACCESS_KEY=`, `STORAGE_PROVIDER=s3`. Endpoint అదే page చివర కనిపిస్తుంది.
5. `start.bat` run చేయండి. ముందు తయారైన పాత files కొత్త చోటికి వెళ్ళవు; వాటికి **Make new pictures or voice** click చేయండి.

## 10. YouTube

1. <https://console.cloud.google.com> లో కొత్త project తయారు చేయండి.
2. **APIs & Services** → **Library** → **YouTube Data API v3** → **Enable**.
3. **Google Auth Platform** లో app పేరు, మీ email ఇవ్వండి. **Audience** లో **External** ఎంచుకుని, **Test users** లో channel ఉన్న Google email చేర్చండి.
4. **Clients** → **Create client** → **Web application**. **Authorized redirect URIs** లో ఇది పెట్టండి:
   `http://localhost:3100/api/v1/accounts/callback/google`
5. `.env` లో: `GOOGLE_CLIENT_ID=`, `GOOGLE_CLIENT_SECRET=`, `YOUTUBE_ADAPTER=google`. `start.bat` run చేయండి.
6. App లో **Accounts** → test account ని **Disconnect** → **Connect**.

తెలుసుకోవాల్సినవి:

- App "Testing" లో ఉంటే Google ప్రతి 7 రోజులకు access ఆపుతుంది; మళ్ళీ connect చేయాలి. **Audience** లో **Publish app** click చేస్తే ఈ పరిమితి పోతుంది, కానీ sign in లో "unverified app" warning వస్తుంది.
- Google మన app ని audit చేసే వరకు videos **private** గానే ఉంటాయి. App "Manual step needed" అని చూపిస్తుంది.

## 11. Instagram, Facebook

ముందు: Instagram account ని **Professional** (Business) గా మార్చి, మీ Facebook Page కి link చేయండి.

1. <https://developers.facebook.com/apps> → **Create App**. Page posts, Instagram content కి సంబంధించిన use cases ఎంచుకోండి ("Manage everything on your Page", "Manage messaging & content on Instagram"). Instagram కి **API setup with Facebook Login** ఎంచుకోండి.
2. ఈ permissions చేర్చండి: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `publish_video`, `read_insights`, `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`.
3. **App settings** → **Basic** లో App ID, App secret కనిపిస్తాయి.
4. `.env` లో: `META_APP_ID=`, `META_APP_SECRET=`, `INSTAGRAM_ADAPTER=meta`, `FACEBOOK_ADAPTER=meta`. Instagram కి పైన 9 కూడా కావాలి. `start.bat` run చేయండి.
5. App లో **Accounts** → **Disconnect** → **Connect**.

Redirect address అడిగితే: `http://localhost:3100/api/v1/accounts/callback/meta`. App "development mode" లో ఉన్నప్పుడు మీ సొంత accounts మాత్రమే పనిచేస్తాయి. App ని Live చేసే వరకు posts మీకు మాత్రమే కనిపించవచ్చు.

ఈ 10, 11 steps ఇంకా నిజమైన accounts తో చేసి చూడలేదు. Screen వేరేగా కనిపిస్తే screenshot పంపండి.

## చేయకూడనివి

- `.env` file ని ఎవరికీ పంపకండి, delete చేయకండి. అందులో secrets ఉన్నాయి.
- `.local` folder ని delete చేయకండి. మీ data (brands, campaigns, videos) అక్కడే ఉంటుంది.

## Problem వస్తే

| కనిపించేది | చేయాల్సింది |
|---|---|
| Port … is used by another program | Message ని Claude కి పంపండి |
| Could not download | Internet చూసి, మళ్ళీ `start.bat` run చేయండి |
| Too many attempts | 15 నిమిషాలు ఆగండి |
| … did not start | Window లో text copy చేసి Claude కి పంపండి |
