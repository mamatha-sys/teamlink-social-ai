# మీ Windows computer లో run చేయడం

Docker, BIOS మార్పులు అవసరం లేదు. మొదటిసారి సుమారు 15 నిమిషాలు. API keys లేకపోయినా నడుస్తుంది; అప్పుడు AI రాసేవి MOCK (నమూనా) గా కనిపిస్తాయి.

కావాల్సినవి: Windows 10 లేదా Windows 11 (64-bit), 8 GB RAM, సుమారు 5 GB ఖాళీ స్థలం, internet.

## 1. Code folder సిద్ధం చేయండి

1. ZIP file మీద right-click, **Extract All…**, folder గా `C:\teamlink-social-ai` ఇవ్వండి.
2. ఆ folder లో `start.bat`, `stop.bat` నేరుగా కనిపించాలి.

## 2. Start చేయండి

1. `start.bat` double-click చేయండి. "Windows protected your PC" అని వస్తే **More info**, **Run anyway**.
2. మీ email అడుగుతుంది. Type చేసి Enter నొక్కండి.
3. మొదటిసారి కావాల్సిన programs download అవుతాయి (సుమారు 300 MB). **Ready** వచ్చే వరకు window close చేయకండి.
4. చివర **Ready** అని, మీ email, password కనిపిస్తాయి. Browser తనంతట తానే open అవుతుంది.
5. Sign in చేసి, పైన **Change password** click చేసి కొత్త password పెట్టండి (కనీసం 12 అక్షరాలు).

Password చూడటం మిస్ అయితే: folder లో `.env` file ని Notepad తో open చేయండి. `OWNER_PASSWORD=` పక్కన ఉంటుంది. మీరు password మార్చాక అది పనిచేయదు.

## 3. రోజూ

- Start: `start.bat`. Computer restart చేసిన ప్రతిసారీ run చేయాలి.
- **Ready** వచ్చాక ఆ window close చేయవచ్చు; app నడుస్తూనే ఉంటుంది.
- Stop: `stop.bat`. Data పోదు.
- Computer off లేదా sleep లో ఉంటే app ఆగుతుంది.
- App: <http://localhost:3100>. Workflow history: <http://localhost:8233>.

## 4. కొత్త version వచ్చినప్పుడు

కొత్త ZIP ని **అదే folder** లోకి extract చేసి, **Replace the files** click చేసి, `start.bat` run చేయండి. మీ `.env`, data అలాగే ఉంటాయి.

## 5. నిజమైన Claude ని ON చేయడం (ఎప్పుడైనా)

Key లేకుండా strategy, calendar, posts నమూనా text తో వస్తాయి. నిజమైన plan కావాలంటే:

1. <https://platform.claude.com> లో account తెరిచి, **Billing** లో credit వేయండి. అక్కడ నెలవారీ spend limit కూడా పెట్టండి.
2. **API keys** → **Create key**. Key ని copy చేయండి. దాన్ని chat లో ఎక్కడా paste చేయకండి.
3. `C:\teamlink-social-ai\.env` ని Notepad తో open చేయండి.
4. `ANTHROPIC_API_KEY=` పక్కన key paste చేయండి. `LLM_PROVIDER=mock` ని `LLM_PROVIDER=anthropic` గా మార్చి save చేయండి.
   ఈ lines కనిపించకపోతే file చివర రెండూ చేర్చండి.
5. `start.bat` run చేయండి. పైన పసుపు banner లో "Writing AI" ఇక కనిపించకూడదు.

## 6. Checking AI (Gemini) ని ON చేయడం (ఎప్పుడైనా)

Claude రాసినదాన్ని వేరే company AI (Gemini) check చేస్తుంది. ముందు పైన 5 చేయండి, తర్వాత:

1. <https://aistudio.google.com> లో sign in చేసి, **Get API key** → **Create API key**. Billing ON చేయండి.
   Free key వాడితే Google ఆ text ని తన products మెరుగుపరచడానికి వాడుకోవచ్చు.
2. `.env` లో `GEMINI_API_KEY=` పక్కన key paste చేసి, `REVIEW_LLM_PROVIDER=mock` ని
   `REVIEW_LLM_PROVIDER=gemini` గా మార్చి save చేయండి. ఈ lines లేకపోతే file చివర చేర్చండి.
3. `start.bat` run చేయండి. Banner లో "Reviewing AI" ఇక కనిపించకూడదు.

## చేయకూడనివి

- `.env` file ని ఎవరికీ పంపకండి, delete చేయకండి. అందులో secrets ఉన్నాయి.
- `.local` folder ని delete చేయకండి. మీ data (brands, campaigns) అక్కడే ఉంటుంది.

## Problem వస్తే

| కనిపించేది | చేయాల్సింది |
|---|---|
| Port … is used by another program | Message ని Claude కి పంపండి |
| Could not download | Internet చూసి, మళ్ళీ `start.bat` run చేయండి |
| Too many attempts | 15 నిమిషాలు ఆగండి |
| … did not start | Window లో text copy చేసి Claude కి పంపండి |
