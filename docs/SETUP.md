# మీ Windows computer లో run చేయడం

మొదటిసారి మొత్తం సుమారు 30 నిమిషాలు. API keys లేకపోయినా నడుస్తుంది; అప్పుడు AI రాసేవి MOCK (నమూనా) గా కనిపిస్తాయి.

కావాల్సినవి: Windows 10 (22H2) లేదా Windows 11 (23H2 లేదా కొత్తది), 8 GB RAM, సుమారు 15 GB ఖాళీ స్థలం.

Docker Desktop 250 మంది కంటే తక్కువ employees, సంవత్సరానికి $10 million కంటే తక్కువ revenue ఉన్న company కి free. అంతకంటే పెద్దదైతే paid subscription కావాలి.

## 1. Docker Desktop install చేయండి (ఒక్కసారే)

**ముందు Virtualization ON ఉందో చూడండి.** Task Manager → **Performance** → **CPU** లో "Virtualization: Enabled" ఉండాలి. "Disabled" అయితే (Lenovo ThinkPad):

1. Restart చేసి, logo కనిపించగానే **F1** నొక్కండి.
2. **Security** → **Virtualization** → **Intel Virtualization Technology** → **Enabled**.
3. **F10** తో save చేయండి.

**Docker install:**

1. <https://www.docker.com/products/docker-desktop/> open చేసి **Download for Windows – AMD64** click చేయండి.
2. Download అయిన file open చేసి, **All-users installation**, **WSL 2** ఎంచుకోండి. Windows permission అడిగితే **Yes**.
3. Computer restart చేయండి.
4. Start menu నుంచి **Docker Desktop** open చేసి **Accept** click చేయండి. Sign in అడిగితే **Skip** చేయవచ్చు.
5. కింద ఎడమ మూలలో **Engine running** అని పచ్చగా కనిపించే వరకు ఆగండి.

"WSL needs updating" అని వస్తే: Start menu లో **PowerShell** open చేసి `wsl --update` type చేసి Enter నొక్కండి. తర్వాత Docker Desktop మళ్ళీ open చేయండి.

## 2. Code folder సిద్ధం చేయండి

1. ZIP file మీద right-click, **Extract All…**, folder గా `C:\teamlink-social-ai` ఇవ్వండి.
2. ఆ folder లో `start.bat`, `docker-compose.yml` నేరుగా కనిపించాలి.

## 3. Start చేయండి

1. `start.bat` double-click చేయండి. "Windows protected your PC" అని వస్తే **More info**, **Run anyway**.
2. మీ email అడుగుతుంది. Type చేసి Enter నొక్కండి.
3. మొదటిసారి 10 నుంచి 20 నిమిషాలు పట్టవచ్చు. Window close చేయకండి.
4. చివర **Ready** అని, మీ email, password కనిపిస్తాయి. Browser తనంతట తానే open అవుతుంది.
5. Sign in చేసి, పైన **Change password** click చేసి కొత్త password పెట్టండి (కనీసం 12 అక్షరాలు).

Password చూడటం మిస్ అయితే: folder లో `.env` file ని Notepad తో open చేయండి. `OWNER_PASSWORD=` పక్కన ఉంటుంది. మీరు password మార్చాక అది పనిచేయదు.

## 4. రోజూ

- Start: Docker Desktop open చేసి, `start.bat`.
- Stop: `stop.bat`. Data పోదు.
- App: <http://localhost:3100>. Workflow history: <http://localhost:8233>.

## 5. కొత్త version వచ్చినప్పుడు

కొత్త ZIP ని **అదే folder** లోకి extract చేసి, **Replace the files** click చేసి, `start.bat` run చేయండి. మీ `.env`, data అలాగే ఉంటాయి.

## 6. నిజమైన Claude ని ON చేయడం (ఎప్పుడైనా)

Key లేకుండా strategy, calendar నమూనా text తో వస్తాయి. నిజమైన plan కావాలంటే:

1. <https://platform.claude.com> లో account తెరిచి, **Billing** లో credit వేయండి. అక్కడ నెలవారీ spend limit కూడా పెట్టండి.
2. **API keys** → **Create key**. Key ని copy చేయండి. దాన్ని chat లో ఎక్కడా paste చేయకండి.
3. `C:\teamlink-social-ai\.env` ని Notepad తో open చేయండి.
4. `ANTHROPIC_API_KEY=` పక్కన key paste చేయండి. `LLM_PROVIDER=mock` ని `LLM_PROVIDER=anthropic` గా మార్చి save చేయండి.
   ఈ lines కనిపించకపోతే file చివర రెండూ చేర్చండి.
5. `start.bat` run చేయండి. పైన పసుపు banner లో "Writing AI" ఇక కనిపించకూడదు.

## చేయకూడనివి

- `.env` file ని ఎవరికీ పంపకండి, delete చేయకండి. అందులో secrets ఉన్నాయి.
- Docker Desktop లో **Volumes** delete చేయకండి. మీ data అక్కడే ఉంటుంది.

## Problem వస్తే

| కనిపించేది | చేయాల్సింది |
|---|---|
| Docker is not running | Docker Desktop open చేసి Engine running వరకు ఆగి, మళ్ళీ `start.bat` |
| port is already allocated | 3100 లేదా 8233 ని వేరే program వాడుతోంది. Message ని Claude కి పంపండి |
| Too many attempts | 15 నిమిషాలు ఆగండి |
| Something did not start | Window లో text copy చేసి Claude కి పంపండి |
