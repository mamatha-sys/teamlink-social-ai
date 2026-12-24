# Autonomous AI Social Media Marketing Platform – పూర్తి ప్రొడక్ట్ ప్లాన్

Dec 10, 2026 · @VASU

## సారాంశం – తీర్పు, ముఖ్య నిర్ణయాలు

**ఈ ప్లాట్‌ఫార్మ్ నిర్మించదగినదే, కానీ master prompt లో అడిగినదంతా (24 agents, 37 modules, visual workflow builder, 3+ platforms) ఒకేసారి కాకుండా 4 దశల్లో నిర్మించాలి; మొదటి paying customer కి ముందు కావాల్సింది 14 agents, ఒక fixed workflow మాత్రమే.**

| అంశం | నిర్ణయం / అంకె | వివరాలు |
| --- | --- | --- |
| Product | ఒక brief ఇస్తే research → strategy → content → approval → publish → analytics → improvement. తేడా: Telugu/Hindi/English, ప్రతి plan లో approval | సెక్షన్ 1, 2 |
| "Autonomous" అంటే | approval తప్ప మిగతాదంతా ఆటోమేటిక్. ప్రతి account మొదటి publish, sensitive విషయాలు (health, finance, legal, politics) ఎప్పుడూ manual. Publish చేయగలిగేది A11 ఒక్కటే, అది కూడా approval id తోనే | సెక్షన్ 3, 16 |
| Agents | 24 (మీ prompt లోని 13 + కొత్తగా 11: Brand Guardian, Fact-Check, Compliance, QC, Trend Scout, Localization, Thumbnail, Experiment, Inbox, Cost Controller, Reporting) | సెక్షన్ 3, 4 |
| Stack | Next.js + TypeScript, Python FastAPI, Temporal, PostgreSQL (RLS), Redis, Cloudflare R2, Remotion + FFmpeg | సెక్షన్ 5, 13 |
| Critical path | Meta Business Verification + App Review కి 4–8 వారాలు (అంచనా), Google OAuth verification. మొదటి వారంలోనే మొదలుపెట్టాలి | సెక్షన్ 8, 20 |
| Platform పరిమితులు | YouTube: ఒక API project కి రోజుకు 100 uploads. Instagram: ఒక account కి 24 గంటల్లో 100 posts | సెక్షన్ 7, 8 |
| ఒక 30-day campaign AI ఖర్చు | సుమారు ₹4,340 (economy) నుంచి ₹7,800 (standard) | సెక్షన్ 19 |
| Platform స్థిర ఖర్చు | MVP లో నెలకు సుమారు ₹20,700; 50 tenants కి ₹82,200 | సెక్షన్ 19 |
| Pricing (ప్రతిపాదన) | Starter ₹5,999, Growth ₹12,999, Agency ₹24,999; gross margin 33–42%. పూర్తి avatar వీడియోలు అడిగితే నష్టం, అందుకే credits + A23 caps | సెక్షన్ 19 |
| నిర్మాణ ఖర్చు | మీరు + AI coding assistant + part-time developer: సుమారు ₹6 లక్షలు, 6 నెలలు. 3-person team: ₹14.6 లక్షలు, 4 నెలలు. Agency: ₹25–40 లక్షలు | సెక్షన్ 19 |
| Break-even | పై మూడు మార్గాలకు వరుసగా 18, 64, 35 Growth customers | సెక్షన్ 19 |
| Timeline | Phase 0: 2–3 వారాలు. MVP: లక్ష్యం 10–12 వారాలు, వాస్తవికంగా 14–18. V1: 12–16. V2: 16+ | సెక్షన్ 20 |

**తదుపరి అడుగు:** Phase 0. Teamlink సొంత brand కి, ఒకటి రెండు పరిచయస్తుల businesses కి 2–3 campaigns ను scripts + manual steps తో నడిపి, content నాణ్యత మరియు డబ్బు చెల్లించే ఆసక్తి ఉందో లేదో నిరూపించడం; అదే వారంలో Meta, Google verification దరఖాస్తులు.

**ఈ డాక్యుమెంట్ ఎలా తయారైంది:** సెక్షన్ 1–20 ను 20 research agents విడివిడిగా రాశాయి. ధరలు డిసెంబర్ 2026 నాటివి, కొన్ని vendor పేజీల నుంచి, కొన్ని search snippets నుంచి; అంచనాలకు "(అంచనా)" గుర్తు ఉంది. సెక్షన్ల మధ్య వచ్చిన తేడాలు, ధృవీకరించనివి సెక్షన్ 21 లో ఉన్నాయి. మీ master prompt security సెక్షన్ మధ్యలో ("Data retention" దగ్గర) ఆగిపోయింది; ఆ భాగాన్ని సెక్షన్ 16 లో పూర్తి చేశాం.

## 1. Product vision, మార్కెట్, positioning

**ఇప్పుడున్న tools రెండు రకాలు: schedule చేసేవి, లేదా ఒక్కో post/video తయారు చేసేవి. Research నుంచి publish, ఆ తర్వాత నేర్చుకోవడం వరకు మొత్తం పనిని Telugu/Hindi/English లో, మనిషి approval తో చేసే product భారతీయ చిన్న వ్యాపారాలకు లేదు. ఆ ఖాళీనే మన product భర్తీ చేస్తుంది.**

### సమస్య

ఒక clinic లేదా coaching centre కి నెలకు 20-30 posts కావాలంటే ఈ రోజు మూడు దారులే ఉన్నాయి: agency ని పెట్టుకోవడం (ఖర్చు ఎక్కువ), freelancer (నాణ్యత నిలకడగా ఉండదు), లేదా owner స్వయంగా 4-5 tools వాడటం (సమయం ఉండదు). Scheduler tools ఖాళీ calendar ఇస్తాయి, కానీ ఏమి post చేయాలో చెప్పవు. AI generators content ఇస్తాయి, కానీ market research, Telugu నాణ్యత, claims తనిఖీ, performance నుంచి నేర్చుకోవడం ఉండవు.

### Ideal customers

| Segment | ఉదాహరణ | ప్రధాన అవసరం |
| --- | --- | --- |
| Clinics, hospitals | Hyderabad లో dental clinic | నమ్మకం కలిగించే content, health claims పై కఠిన review |
| Coaching centres | Bengaluru లో NEET coaching | Admission season campaigns, results posts |
| Local SMBs | Real estate, jewellery, restaurants | స్థానిక భాషలో క్రమం తప్పని posting |
| Agencies | 5-30 clients ఉన్న చిన్న agency (Teamlink సొంత agency తో సహా) | Client వారీ workspace, approval, reports |
| Regional-language businesses | Telugu/Hindi లో మాత్రమే మాట్లాడే customers ఉన్నవారు | సరైన script, voiceover, subtitles |

### Competitors (ధరలు Dec 2026 నాటివి; monthly billing, వేరుగా చెప్పకపోతే)

| Tool | ప్రారంభ ధర | ఏమి automate చేస్తుంది | ఏమి చేయదు |
| --- | --- | --- | --- |
| [Buffer](https://buffer.com/pricing) | Essentials $6/channel, Team $12/channel | Scheduling, AI caption assistant, analytics; approval Team లో | Research, video తయారీ, strategy |
| [Hootsuite](https://www.hootsuite.com/select-plan) | Standard $99/user, Advanced $399/user (annual) | Scheduling, inbox, listening; [approval workflow Advanced లో మాత్రమే](https://www.socialpilot.co/insights/hootsuite-pricing) | Content తయారీ; SMB కి చాలా ఖరీదు |
| [Later](https://later.com/pricing/) | Starter $25, Growth $50, Scale $110 | Visual calendar, కొద్ది AI caption credits; approvals Growth నుంచి | Video, research |
| [Metricool](https://metricool.com/pricing/) | Starter $25 (5 brands), Advanced $53 నుంచి (annual) | Analytics, competitor numbers, scheduling | Content తయారీ |
| [SocialBee](https://socialbee.com/pricing) | $29 / $49 / $99 | Category-based recycling, AI captions | Video, local language నాణ్యత |
| [Predis.ai](https://predis.ai/pricing/) | Core $32, Rise $79 ([yearly అయితే సుమారు $19 / $40](https://admakeai.com/alternatives-to/predis-ai/pricing)) | Prompt నుంచి post, carousel, short video; auto-post Rise నుంచి | Deep research, fact-check, learning loop |
| [Ocoya](https://www.ocoya.com/pricing) | Starter $29, Team $79, Agency $199 ([Sept 2026 లో మారిన ధరలు](https://pricingsaas.com/companies/ocoya/diffs/2026W38); నేరుగా verify కాలేదు) | AI copy + scheduling + ecommerce posts | Video pipeline, Indian languages |
| [InVideo AI](https://invideo.io/pricing/) | [Starter $20, Plus $60, Max $150 నుంచి](https://www.zemith.com/en/learn/invideo-pricing); credits ఆధారం, ధరలు తరచూ మారుతున్నాయి | Prompt నుంచి పూర్తి video (script, footage, voiceover) | Calendar, publishing strategy, analytics |
| [Zoho Social](https://www.zoho.com/social/pricing.html) (India) | [Standard ₹600, Professional ₹1,725, Premium ₹2,595](https://productgrowth.in/tools/marketing/zoho-social/) (yearly billing) | Scheduling, monitoring, CRM link; INR billing | Content తయారీ దాదాపు లేదు |

### Gap, మన differentiation

- **End-to-end:** ఒక brief ఇస్తే A02 Market Research నుంచి A11 Publishing, A12 Analytics, A13 Self-Improvement వరకు ఒకే workflow. Customer 4 tools కలపాల్సిన పని లేదు.
- **Telugu/Hindi/English first:** A19 Localization, Sarvam voiceover, Noto Sans Telugu తో composite చేసిన text. పై tools లో ఏదీ Telugu ని ప్రధాన భాషగా చూడదు.
- **Approval లోపలే ఉంది:** Hootsuite లో approval $399 tier లో వస్తుంది; మన దగ్గర ప్రతి tier లో ఉంటుంది. Health, finance, legal, politics content కి ఎప్పుడూ manual approval.
- **భారతీయ compliance:** AI-labelling (IT Rules), YouTube `containsSyntheticMedia` flag, వైద్య ప్రకటనల claims తనిఖీ (A15, A16).
- **INR ధర, GST invoice, UPI.**

### Product principles

1. Official APIs మాత్రమే; platform పరిమితులను దాటే ప్రయత్నం ఎప్పుడూ లేదు.
2. Social passwords store చేయము; OAuth tokens మాత్రమే, encrypt చేసి.
3. Competitor content ని copy చేయము; patterns నేర్చుకుంటాం, content కొత్తగా రాస్తాం.
4. Voice cloning కి వ్రాతపూర్వక consent తప్పనిసరి.
5. Virality హామీ ఇవ్వము; కొలవగలిగే ప్రయత్నం, నిజాయితీ reports ఇస్తాం.
6. ప్రతి AI provider adapter వెనుక ఉంటుంది; keys code లో ఉండవు.
7. మొదటి publish ఎప్పుడూ మనిషి చేతిలో.
8. Template లాంటి generic content కాదు; ప్రతి brand కి ప్రత్యేక కోణం (YouTube "inauthentic content" నియమం దృష్ట్యా).

### MVP, తర్వాత

|  | MVP (మొదటి release) | తర్వాత |
| --- | --- | --- |
| Platforms | YouTube (Shorts + long), Instagram, Facebook | LinkedIn, X, Pinterest, Threads, Google Business Profile |
| భాషలు | Telugu, Hindi, English | Tamil, Kannada, ఇతరాలు |
| Content | Image posts, carousels, 30-60 sec vertical videos, voiceover, subtitles, thumbnails | Long-form video, generative video clips, voice clone |
| Agents | A01-A12, A14-A17, A19, A20, A23 | A13 పూర్తి auto-learning, A18, A21, A22, A24 |
| Approval | Manual మాత్రమే | Low-risk auto-approve (optional) |
| Tenancy | సొంత agency + కొద్ది pilot customers | Self-serve signup, white-label |

### Pricing ladder (అంచనా)

ఆధారం: 45 sec avatar video కి API ఖర్చు సుమారు $2.25 (₹200), image కి ₹3-4, కాబట్టి video సంఖ్యే ప్రధాన ఖర్చు. అన్ని ధరలు నెలకు, GST అదనం.

| Tier | ధర (అంచనా) | ఎవరికి | ఏమి వస్తుంది |
| --- | --- | --- | --- |
| Starter | ₹2,999 | ఒక clinic / shop | 1 brand, 3 channels, 30 posts (అందులో 8 short videos, avatar లేకుండా), 1 భాష, manual approval |
| Growth | ₹7,999 | Coaching centre, పెరుగుతున్న SMB | 1 brand, 60 posts (20 videos, అందులో 8 avatar), 3 భాషలు, competitor report, monthly report |
| Pro | ₹14,999 | Multi-branch వ్యాపారం | 3 brands, 150 posts (50 videos), A/B experiments, priority rendering |
| Agency | ₹29,999 నుంచి | Agencies | 10 brands, client approval portal, white-label reports; అదనపు brand ₹2,500 |

**గమనిక:** పై ladder మార్కెట్ ధరల ఆధారిత మొదటి ప్రతిపాదన. ఖర్చు లెక్కల తర్వాత వచ్చిన తుది ప్రతిపాదన సెక్షన్ 19 లో ఉంది (Starter ₹5,999, Growth ₹12,999, Agency ₹24,999); తేడా వచ్చినచోట సెక్షన్ 19 ప్రామాణికం.

- పరిమితి దాటితే credit packs (ఉదా: 10 అదనపు avatar videos ₹2,500) (అంచనా).
- పోలిక: Starter ధర Predis.ai Core ($32, సుమారు ₹2,900) స్థాయిలో ఉంది, కానీ research, Telugu, approval, publishing అన్నీ కలిపి ఇస్తుంది. Agency రుసుము (సాధారణంగా నెలకు ₹15,000 పైన) (అంచనా) కంటే చాలా తక్కువ.
- Pilot customers తో 2-3 నెలలు నిజమైన unit cost కొలిచిన తర్వాతే ధరలు ఖరారు చేయాలి.

## 2. పూర్తి ఉదాహరణ – ఒక brief నుంచి publish వరకు (14 stages)

**ఒక వాక్యం brief నుంచి publish అయిన Reel వరకు 14 stages లో 24 agents పని చేస్తాయి; కానీ ఈ campaign వైద్య రంగానికి సంబంధించినది కాబట్టి ప్రతి piece మనిషి approval తర్వాతే publish అవుతుంది.**

Brief: *"Create a 30-day social media marketing campaign to promote digital marketing services for doctors in Hyderabad"*. ఇక్కడ ప్రకటనదారు ఒక marketing agency, audience డాక్టర్లు.

| # | Stage | Agents | Output |
| --- | --- | --- | --- |
| 1 | Concept input | A01, A23 | brief + budget అంచనా |
| 2 | Concept analysis | A01, A16, A19 | parsed brief, risk tier |
| 3 | Market research | A02, A03, A18 | audience, competitors, trends |
| 4 | Strategy | A04, A14 | persona, pillars, brand voice |
| 5 | Calendar | A04, A18, A21 | 30-day calendar |
| 6 | Scripts | A05, A15, A19 | scripts, captions |
| 7 | Creative production | A06, A07, A08, A20 | video, voiceover, subtitles, cover |
| 8 | Optimization | A09, A10 | platform-wise metadata |
| 9 | Quality control | A17, A14, A15, A16 | QC report |
| 10 | Approval | మనిషి + A01 | approve / edit / reject |
| 11 | Publishing | A11 | post IDs, URLs |
| 12 | Monitoring | A12, A22 | metrics, comments |
| 13 | Self-optimization | A13, A21 | improvement proposals |
| 14 | Reporting | A24, A23 | weekly report, cost |

### Stages 1–2: parsed brief

```json
{
  "business": "MedGrow Digital (ఉదాహరణ పేరు)",
  "offer": "digital marketing services for doctors and clinics",
  "audience": "clinic-owner doctors, small hospitals",
  "location": "Hyderabad, Telangana",
  "languages": ["te", "en"],
  "objective": "lead_generation",
  "duration_days": 30,
  "platforms": ["youtube_shorts", "instagram", "facebook"],
  "risk_tier": "sensitive",
  "risk_reasons": ["health-adjacent", "regulated profession (NMC)"],
  "approval_mode": "manual_always",
  "missing_fields": ["monthly_budget", "brand_assets"]
}
```

`missing_fields` ఉంటే A01 ముందు user ని అడుగుతుంది; ఊహించి ముందుకు వెళ్లదు.

### Stages 3–4: research, persona, pillars

A03 competitor pages లో topics, formats, posting frequency మాత్రమే గమనిస్తుంది; వారి content ని copy చేయదు.

**Persona – "Dr. Kavya, 38"**: Kukatpally లో సొంత dermatology clinic; రోజుకు 25–30 patients (అంచనా); Instagram page ఉంది కానీ నెలకు 2 posts మాత్రమే; భయం – "ads వేస్తే medical council notice వస్తుందా?"; కోరిక – నియమాలకు లోబడి కొత్త patients కి కనిపించడం.

**4 content pillars**

- **Compliance-first marketing** – డాక్టర్లు ఏం చేయవచ్చు, ఏం చేయకూడదు
- **Local discoverability** – Google Business Profile, "near me" searches
- **Patient education content** – అవగాహన వీడియోలు ఎలా చేయాలి
- **Clinic operations & trust** – appointment, reviews కి జవాబు, website

### Stage 5: calendar (మొదటి 7 రోజులు)

| Day | Platform | Format | Topic |
| --- | --- | --- | --- |
| 1 | Instagram + YouTube Shorts + Facebook | 45s Reel | Testimonial videos పెట్టవచ్చా? NMC నియమాలు |
| 2 | Instagram | Carousel (6 slides) | Google Business Profile లో 5 సాధారణ తప్పులు |
| 3 | YouTube Shorts | 30s Short | "Best Doctor" అని రాయకూడదు – ఎందుకు? |
| 4 | Facebook | Image post | Clinic page లో ఉండాల్సిన వాస్తవ సమాచారం checklist |
| 5 | Instagram + Facebook | 45s Reel | అవగాహన వీడియోకి 3 సులభ ideas |
| 6 | YouTube | 4-min video | Clinic website లో ఉండాల్సిన 7 pages |
| 7 | Instagram | Story poll | మీ clinic కి patients ఎక్కడి నుంచి వస్తున్నారు? |

### Stage 6: Day 1 Reel script (45 సెకన్లు, Telugu)

| భాగం | సమయం | Script |
| --- | --- | --- |
| 1. Opening hook | 0–3s | డాక్టర్ గారూ, మీ Instagram లో patient testimonial వీడియో పెట్టారా? జాగ్రత్త! |
| 2. Problem | 3–10s | చాలా clinics ఇంకా "Best Doctor", "100% success" అని ads వేస్తున్నాయి. NMC అక్టోబర్ 2026 guidelines ప్రకారం ఇవి చేయకూడదు. |
| 3. Main content | 10–25s | మరి ఏం చేయవచ్చు? ఒకటి – వ్యాధుల గురించి అవగాహన వీడియోలు. రెండు – clinic చిరునామా, సమయాలు, సౌకర్యాలు వంటి వాస్తవ సమాచారం. మూడు – Google Business Profile ని పూర్తిగా నింపడం. |
| 4. Example | 25–33s | ఉదాహరణకు, ఒక diabetologist "షుగర్ ఉన్నవారు పాదాలను ఎలా కాపాడుకోవాలి" అని చిన్న వీడియో చేస్తే, అది ప్రకటన కాదు – ప్రజలకు ఉపయోగపడే సమాచారం. |
| 5. Engagement | 33–38s | మీ clinic page లో ఇప్పుడు ఏ రకం content ఎక్కువ ఉంది? Comment లో చెప్పండి. |
| 6. CTA | 38–43s | నియమాలకు లోబడి content plan కావాలంటే, bio లోని link లో ఉచిత consultation book చేసుకోండి. |
| 7. Closing | 43–45s | నమ్మకం ప్రకటనలతో కాదు, సరైన సమాచారంతో వస్తుంది. |

### Stages 7–8: production, platform metadata

A07 Sarvam Bulbul తో Telugu voiceover; A06 FFmpeg/Remotion తో 9:16 video; subtitles Noto Sans Telugu తో composite; A20 cover image. A10 ఒకే video కి మూడు వేర్వేరు metadata sets ఇస్తుంది:

|  | YouTube Shorts | Instagram Reel | Facebook |
| --- | --- | --- | --- |
| Title / first line | డాక్టర్లు Testimonial వీడియోలు పెట్టవచ్చా? NMC 2026 నియమాలు #Shorts | Testimonial వీడియో పెట్టే ముందు ఇది చూడండి 👇 | Hyderabad డాక్టర్లకు: clinic ప్రచారంలో ఏది సరైనది, ఏది కాదు? |
| Caption / description | Search కోసం 2 వాక్యాల వివరణ + NMC notice link + consultation link | 3 చిన్న వాక్యాలు, "Save చేసుకోండి", link in bio | 4–5 వాక్యాల వివరణ, ప్రశ్నతో ముగింపు, direct link |
| Hashtags | #DoctorMarketing #NMCGuidelines #Telugu | #HyderabadDoctors #ClinicMarketing #DoctorsOfInstagram #TeluguReels #HealthcareMarketing | #HyderabadDoctors #ClinicGrowth |
| ప్రత్యేక settings | `status.containsSyntheticMedia` (AI voice/avatar ఉంటే) | cover frame, AI label | Page Reel, AI label |

### Stage 9: QC result

| Check | Agent | Result |
| --- | --- | --- |
| Brand voice, logo, colours | A14 | Pass |
| NMC claim కి official source ఉందా | A15 | Pass – notice link జత చేశారు |
| "guaranteed results" వంటి వాగ్దానాలు లేవు | A16 | Pass |
| AI-generated label (IT Rules) | A16 | Pass |
| Telugu subtitles spelling, conjuncts | A17 | **Fix** – "consultation" timing 0.4s ఆలస్యం → సరిచేశారు |
| Audio levels, 9:16, 45s లోపు | A17 | Pass |
| Competitor content తో పోలిక | A17 | Pass |

### Stages 10–11: approval, publishing

- Risk tier `sensitive` + ఆ account లో మొదటి publish → **manual approval తప్పనిసరి**. Approver కి video preview, script, మూడు metadata sets, QC report ఒకే screen లో కనిపిస్తాయి; Approve / Edit / Reject.
- Approve అయ్యాక A11 OAuth tokens తో (passwords ఎప్పుడూ కాదు) official APIs ద్వారా schedule చేస్తుంది: YouTube Data API `videos.insert`, Instagram Graph API, Facebook Pages API. ప్రతి publish కి post ID, URL, సమయం `publish_log` లో నమోదు అవుతాయి; fail అయితే Temporal retry చేస్తుంది.

### Stages 12–14: metrics, improvement, report

**Week 1 metrics – కేవలం ఉదాహరణ సంఖ్యలు, నిజమైన ఫలితాలు లేదా వాగ్దానం కాదు:**

| Platform | Views | Avg watch | Saves/Shares | Leads |
| --- | --- | --- | --- | --- |
| Instagram Reel | 2,400 | 21s | 85 | 3 |
| YouTube Shorts | 1,100 | 27s | 12 | 1 |
| Facebook | 600 | 14s | 9 | 0 |

**A13 ప్రతిపాదన (ఉదాహరణ):** "NMC నియమాలు" అనే పదం hook లో ఉన్న videos కి 3-second retention ఎక్కువగా ఉంది; వచ్చే వారం 2 అదనపు compliance Reels చేర్చాలి, Facebook కి 30s version ప్రయత్నించాలి. A21 రెండు hooks తో A/B test నడుపుతుంది. Strategy మార్పు user ఒప్పుకున్నాకే అమలవుతుంది. A24 వారపు report లో metrics, ఖర్చు (A23), తదుపరి ప్రణాళిక ఇస్తుంది.

### A16 Compliance ఎందుకు: డాక్టర్ల సొంత pages కి నియమాలు

ఈ platform ని డాక్టర్ లేదా hospital సొంత page కోసం వాడితే నియమాలు కఠినం. [IMC Regulations 2002](https://www.nmc.org.in/rules-regulations/code-of-medical-ethics-regulations-2002/) లోని 6.1 ప్రకారం patients ని నేరుగా లేదా పరోక్షంగా solicit చేయడం unethical; 2023 లో వచ్చిన కొత్త regulations నిలిపివేయబడ్డాయి కాబట్టి 2002 నియమాలే అమలులో ఉన్నాయి ([LawBhoomi](https://lawbhoomi.com/advertisement-by-doctors-in-india-legal-and-ethical-rules/)). NMC 6 అక్టోబర్ 2026 న "Guidelines on Ethical Advertising and Public Communication" విడుదల చేసింది ([notice PDF](https://medicaldialogues.in/pdf_upload/2026/10/07/nmc-guidelines-on-ethical-advertising-and-public-communication-478642.pdf), [Medical Dialogues](https://medicaldialogues.in/health-news/nmc/nmc-issues-ethical-advertising-public-communication-guidelines-for-doctors-hospitals-details-180731), [The South First](https://thesouthfirst.com/health/doctors-on-instagram-nmc-says-no-to-patient-testimonials-paid-ads-ai-promotions-and-guaranteed-claims/)). Tenant type `medical_practitioner` లేదా `hospital` అయితే A16 ఇవి flag చేసి ఆపాలి:

- Patient testimonials, reviews, success stories, celebrity patients
- Before-after photos; patient ముఖం లేదా గుర్తించగల వివరాలు
- "Best Doctor", "No.1 Specialist", "100% success", "guaranteed cure", "painless treatment"
- Discounts, limited-period offers, coupons, cashback, free procedures; భయపెట్టే marketing
- AI తో సృష్టించిన patient images, voices, testimonials లేదా synthetic endorsements; commercial ప్రయోజనం కోసం AI-generated promotional campaigns
- కొనుగోలు చేసిన followers, reviews, ratings
- Post లో డాక్టర్ పేరు, qualification, registration number లేకపోవడం

అనుమతి ఉన్నవి: ఆరోగ్య అవగాహన content (సొంత practice ప్రచారం లేకుండా), clinic చిరునామా, సౌకర్యాలు, fees వంటి వాస్తవ సమాచారం. Agency ద్వారా చేసినా బాధ్యత డాక్టర్ దే; శిక్షలు warning నుంచి registration suspension, register నుంచి తొలగింపు వరకు ఉన్నాయి. అందుకే డాక్టర్ pages కి auto-approve ఎప్పుడూ ఉండదు, AI avatar "డాక్టర్" గా వైద్య సలహా ఇవ్వదు.

## 3. Multi-agent architecture – 24 agents

**24 "agents" లో నిజంగా LLM తో ఆలోచించాల్సినవి 13 మాత్రమే; 4 plain code, 7 hybrid. వీటన్నింటినీ A01 అనే Temporal workflow నడిపిస్తుంది, agents ఒకరితో ఒకరు chat చేయరు, versioned campaign state ద్వారా మాత్రమే పని అందిస్తారు.**

### 24 agents పట్టిక

Permissions: R = read only, D = write drafts, P = publish. Type: LLM / Code (deterministic) / Hybrid (code + LLM).

| ID | Name | Type | బాధ్యత | Main tools | Perm | Main output | Human gate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A01 | Master Orchestrator | Hybrid | Brief ను tasks గా విడగొట్టడం, క్రమం, deadlines, cost tracking | Temporal, LLM (planning మాత్రమే) | D | Execution graph | Yes (plan approval) |
| A02 | Market Research | LLM | Market, audience, local context పరిశోధన | Web search, pgvector | R | Research brief + sources | No |
| A03 | Competitor Intelligence | LLM | Competitors యొక్క public content patterns విశ్లేషణ (copy చేయదు) | Official APIs, web search | R | Competitor gap report | No |
| A04 | Content Strategy | LLM | Pillars, funnel, content calendar | Campaign state | D | 30-day calendar | Yes |
| A05 | Content Writing | LLM | Scripts, captions, hooks | LLM, brand kit | D | Script + caption drafts | No |
| A06 | Video Production | Hybrid | Script నుంచి scene plan, render | FFmpeg, Remotion, avatar/video adapters | D | Video file | No |
| A07 | Voice & Audio | Hybrid | Voiceover, music, subtitles timing | TTS/STT adapters (Sarvam) | D | Audio + SRT | Yes (voice clone consent) |
| A08 | Graphic Design | Hybrid | Images, carousels; Telugu text ను real fonts తో composite | Image adapters, templates | D | Image set | No |
| A09 | SEO & Discoverability | LLM | Titles, descriptions, tags, hashtags | Keyword data, LLM | D | Metadata options | No |
| A10 | Platform Optimization | Hybrid | ప్రతి platform కు aspect ratio, length, format | Rules table, FFmpeg | D | Platform variants | No |
| A11 | Publishing & Scheduling | Code | Approved content ను official APIs తో publish | YouTube/Meta APIs, OAuth vault | P | Post ID + URL | Yes (approval token) |
| A12 | Analytics | Code | Metrics సేకరణ, normalize | Platform analytics APIs, SQL | R | Metrics tables | No |
| A13 | Self-Improvement | LLM | ఏది పని చేసిందో నేర్చుకుని సూచనలు | Analytics data, pgvector | D | Change proposals | Yes |
| A14 | Brand Guardian | LLM | Tone, colours, నిషేధిత పదాలు తనిఖీ | Brand kit, vision LLM | D (verdict) | Pass/fail + reasons | No |
| A15 | Fact-Check & Claims | LLM | ప్రతి factual claim కు source | Web search, sources list | D (verdict) | Claims ledger | Yes (sensitive) |
| A16 | Compliance & Policy | Hybrid | Platform policy, AI label, India చట్టాలు | Rules engine + LLM | D (verdict, block) | Compliance verdict | Yes (flagged) |
| A17 | Quality Control | Hybrid | Technical checks + ఒక LLM review | ffprobe, loudness, OCR, LLM | D (verdict) | QC report | No |
| A18 | Trend & Calendar Scout | LLM | పండుగలు, local events, trends | Calendar data, web search | R | Opportunity list | No |
| A19 | Localization | LLM | Telugu/Hindi/English అనువాదం, transcreation | LLM, glossary | D | Localized text | Yes (Telugu తొలి review) |
| A20 | Thumbnail & Cover | Hybrid | Thumbnail, cover options | Image adapters, templates | D | 2-3 thumbnails | No |
| A21 | Experiment (A/B) | Code | Variants కేటాయింపు, ఫలితాల గణన | SQL, statistics | D | Experiment result | No |
| A22 | Community & Inbox | LLM | Comments/DMs వర్గీకరణ, reply drafts | Platform APIs (read), LLM | D | Reply drafts | Yes |
| A23 | Cost & Budget Controller | Code | ప్రతి task ఖర్చు లెక్క, budget దాటితే ఆపడం | Usage meters, price table | R + stop | Cost ledger, stop signal | Yes (budget పెంపు) |
| A24 | Reporting | LLM | Client కు వారం/నెల report | Metrics, LLM | D | Report PDF/page | No |

Publish permission ఉన్నది A11 ఒక్కదానికే. మిగతా ఏ agent దగ్గరా OAuth tokens ఉండవు.

### A14-A24 ఎందుకు చేర్చాం

Master prompt లోని A01-A13 "content తయారు చేసి publish చేయడం" వరకు సరిపోతాయి. కానీ hard rules ను అమలు చేసే యజమాని వాటిలో ఎవరూ లేరు. అందుకే:

- **రక్షణ (A14-A17):** doctors campaign లో ఒక తప్పు health claim account ను, client పేరును దెబ్బతీస్తుంది. YouTube "inauthentic content" నియమం, IT Rules AI-labelling కూడా ఇక్కడే తనిఖీ అవుతాయి. Content రాసే agent తన పనిని తానే ఆమోదించకూడదు.
- **India అవసరాలు (A18, A19):** Telugu content అంటే అనువాదం కాదు, transcreation; పండుగల calendar వేరు.
- **వ్యాపారం (A20-A24):** thumbnail, A/B test, inbox, ఖర్చు నియంత్రణ, client report లేకపోతే ఇది SaaS product కాదు, కేవలం content generator.

### ఏవి LLM కాకూడదు

| Agent | ఎందుకు plain code |
| --- | --- |
| A11 Publishing | API call ఒకేలా జరగాలి; LLM "నిర్ణయం" తీసుకుంటే double-post లేదా తప్పు account ప్రమాదం |
| A23 Cost | ఖర్చు అంటే కూడిక, పోలిక; LLM అంకెల్లో తప్పు చేయగలదు |
| A12 Analytics, A21 Experiment | API నుంచి data తేవడం, statistics; ఫలితం ప్రతిసారీ ఒకటే రావాలి |
| A17 QC లో ఎక్కువ భాగం | Resolution, duration, audio loudness, subtitle sync, file size, Telugu font rendering: ఇవన్నీ కొలవగలిగేవి. "Hook ఆకట్టుకుంటుందా" అనే ఒక్క ప్రశ్నకే LLM |
| A16, A10 లోని rules | Platform limits, నిషేధిత పదాలు ఒక rules table; అస్పష్టమైన cases కు మాత్రమే LLM |

దీనికి ఆధారం: Anthropic యొక్క [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) ప్రకారం ముందే నిర్ణయించిన code path లో LLM ను వాడటం "workflow", LLM తన దారిని తానే నిర్ణయిస్తే "agent"; సాధ్యమైనంత సరళమైన పరిష్కారంతో మొదలుపెట్టి, అవసరమైనప్పుడే సంక్లిష్టత పెంచమని అది సూచిస్తుంది. Anthropic యొక్క [multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) post ప్రకారం multi-agent systems chat కంటే సుమారు 15 రెట్లు tokens వాడతాయి. కాబట్టి ప్రతి అనవసర LLM agent నేరుగా ఖర్చు పెంచుతుంది.

### Orchestration pattern

1. **A01 = Temporal workflow.** క్రమం, dependencies, deadlines, retries, cost tracking అన్నీ deterministic code. LLM ను ఒకే చోట పిలుస్తుంది: brief ను tasks గా విడగొట్టే planning దశలో. ఆ plan ఒక execution graph గా validate అయ్యాకే అమలు మొదలవుతుంది. అదే Anthropic post లో error వచ్చిన చోటు నుంచే తిరిగి మొదలయ్యే వ్యవస్థ అవసరమని చెప్పారు; Temporal ఇచ్చేది అదే.
2. **Shared, versioned campaign state.** ప్రతి agent state లోని ఒక version చదివి, తన output ను కొత్త version గా రాస్తుంది. Video, audio వంటి పెద్ద files R2 లో ఉంటాయి; state లో reference మాత్రమే. ఇది పైన చెప్పిన post లోని "game of telephone" సమస్యను తప్పిస్తుంది.
3. **Typed handoffs, free-form chat కాదు.** ప్రతి task కు objective, input references, output format, tools, హద్దులు ఉంటాయి. ఉదాహరణ: A05 కు "Day 7, Instagram Reel, 45 sec, Telugu, topic: clinic Google reviews, claims కు source తప్పనిసరి" అని వెళ్తుంది, "ఒక మంచి script రాయి" అని కాదు.
4. **Parallel ఎక్కడ:** A02, A03, A18 ఒకేసారి; ఒక video కు A07, A08, A20 ఒకేసారి. Checks మాత్రం వరుసగా.

### Conflict resolution

Precedence order: **A16 Compliance > A14 Brand > A17 QC > A09 SEO**. A15 Fact-Check తీర్పు A16 తో సమాన స్థాయి; ఇద్దరిలో ఎవరు block చేసినా content ఆగుతుంది.

ఉదాహరణ: A09 title ఇస్తుంది: "ఈ ఒక్క trick తో మీ clinic కు 100% patients guarantee". A16 దీన్ని తిరస్కరిస్తుంది (guarantee claim, health రంగం). A01 కారణంతో సహా A09 కు తిరిగి పంపుతుంది; A09 కొత్త title ఇస్తుంది: "Hyderabad doctors: Google లో మీ clinic కనిపించడానికి 3 మార్గాలు". రెండు సార్లు ప్రయత్నించినా పరిష్కారం కాకపోతే మనిషి దగ్గరకు వెళ్తుంది. Agents పరస్పరం వాదించుకోరు; నిర్ణయం precedence table ది.

### "Validate అయ్యే వరకు పని పూర్తి కాదు"

ప్రతి task మూడు gates దాటాలి:

- **Schema check (code):** output సరైన రూపంలో ఉందా.
- **Automated checks (A17, A16 rules):** కొలవగలిగే ప్రమాణాలు.
- **Reviewer verdict:** A14/A15/A16, అవసరమైతే మనిషి.

Agent "done" అని చెప్పడం సరిపోదు; A01 validation ఫలితం చూశాకే task ను complete గా గుర్తిస్తుంది. రాసే agent, తనిఖీ చేసే agent ఎప్పుడూ వేర్వేరు; ఇది Building effective agents లోని evaluator-optimizer pattern.

Schemas, retry policy, audit log వివరాలు వేరే section లో ఉన్నాయి.

## 4. Agent contracts – schemas, quality score, retry, audit

**ప్రతి agent ఒకే `AgentEnvelope` contract ను పాటిస్తుంది: strict JSON schema తో input/output, రచయిత కాని వేరే model ఇచ్చే 0–100 quality score, error రకాన్ని బట్టి retry, ప్రతి run కు మార్చలేని audit record. ఈ నాలుగు లేకుండా ఏ output కూడా తదుపరి దశకు వెళ్లదు.**

### 4.1 ప్రతి agent కు తప్పనిసరి అంశాలు (`agent_registry`)

| అవసరం | ఎక్కడ నిర్వచిస్తాం | ఉదాహరణ (A11) |
| --- | --- | --- |
| Unique responsibility | `responsibility` (ఒకే వాక్యం) | Approved content ను official API ద్వారా publish చేయడం మాత్రమే |
| Input / output schema | Pydantic model → JSON Schema, `schema_version` | `A11Input@1.2`, `A11Output@1.2` |
| Tools | `allowed_tools[]` allow-list | `platform.publish`, `platform.get_status` |
| Execution permissions | `permissions` (publish, ఖర్చు పరిమితి, data scope) | publish: అవును; content మార్చడం: కాదు |
| Validation rules | 3 layers (4.4) | చెల్లుబాటు అయ్యే `approval_id` తప్పనిసరి |
| Error handling, retry | error class → policy (4.5) | 429 → backoff |
| Quality score | A17 rubric (4.6) | publish కు ముందు ≥85 |
| Audit logs | `audit_log` (4.7) | ప్రతి publish call |
| Performance metrics | `agent_metrics_daily` (4.8) | publish success % |

LLM calls అన్నీ structured outputs (`output_config.format` = `json_schema`) లేదా strict tool calling (`strict: true`) తోనే జరుగుతాయి; free-text ను parse చేయడం ఉండదు. [Claude structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) లో గమనించాల్సినవి: ప్రతి object లో `additionalProperties: false` ఉండాలి, map/dict రకాలు పనిచేయవు (key/value array వాడాలి), `minimum`/`maxLength` వంటి constraints model వైపు అమలు కావు. అందుకే ప్రతి output ను మన code లో Pydantic తో మళ్లీ validate చేస్తాం.

### 4.2 Common agent envelope

```json
{
  "run_id": "run_01JF7Q2A05",
  "parent_run_id": "run_01JF7Q1A01",
  "workflow_id": "campaign-cmp_812-day07",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "idempotency_key": "sha256(org_17|ci_3391|A05|3.2.0|rev0)",
  "org_id": "org_17", "brand_id": "br_42", "campaign_id": "cmp_812", "content_item_id": "ci_3391",
  "agent": {
    "id": "A05", "prompt_version": "A05@3.2.0", "schema_version": "1.4",
    "model_route": "STRONG", "model": "claude-sonnet-5-5"
  },
  "attempt": 1, "revision": 0,
  "permissions": { "tools": ["brand_memory.search", "research_facts.get"], "can_publish": false, "max_cost_inr": 5 },
  "input": {}, "output": {},
  "status": "succeeded",
  "error": null,
  "quality": { "score": 88, "verdict": "auto_pass", "rubric_version": "qc-1.2", "evaluator_run_id": "run_01JF7Q4A17" },
  "usage": { "input_tokens": 6120, "cached_input_tokens": 3900, "output_tokens": 940, "cost_usd": 0.0142, "cost_inr": 1.28, "latency_ms": 8400 },
  "started_at": "2026-12-10T09:14:02+05:30", "finished_at": "2026-12-10T09:14:10+05:30"
}
```

`status` విలువలు: `queued | running | succeeded | needs_revision | needs_human | failed | blocked`. `idempotency_key` ఒకటే అయితే పాత ఫలితాన్నే తిరిగి ఇస్తాం; కొత్త LLM call లేదా కొత్త post జరగదు.

### 4.3 మూడు agents కు ఉదాహరణ schemas

అన్ని fields `required`; విలువ లేకపోతే ఖాళీ string/array ఇస్తారు (optional fields సంఖ్యపై strict mode పరిమితులు ఉన్నాయి).

**A05 Content Writing**

```json
{
  "A05Input": {
    "type": "object", "additionalProperties": false,
    "required": ["platform", "format", "language", "topic", "objective", "target_duration_sec", "brand_voice_summary", "audience_summary", "research_fact_ids", "banned_phrases", "cta", "risk_tier", "revision_notes"],
    "properties": {
      "platform": { "enum": ["youtube", "instagram", "facebook"] },
      "format": { "enum": ["short_video", "long_video", "carousel", "image_post"] },
      "language": { "enum": ["te", "hi", "en", "te-en"] },
      "topic": { "type": "string" },
      "objective": { "enum": ["awareness", "leads", "engagement"] },
      "target_duration_sec": { "type": "integer" },
      "brand_voice_summary": { "type": "string" },
      "audience_summary": { "type": "string" },
      "research_fact_ids": { "type": "array", "items": { "type": "string" } },
      "banned_phrases": { "type": "array", "items": { "type": "string" } },
      "cta": { "type": "string" },
      "risk_tier": { "enum": ["low", "standard", "sensitive"] },
      "revision_notes": { "type": "string" }
    }
  },
  "A05Output": {
    "type": "object", "additionalProperties": false,
    "required": ["hook", "segments", "caption", "hashtags", "cta_text", "claims", "est_duration_sec", "summary"],
    "properties": {
      "hook": { "type": "string" },
      "segments": { "type": "array", "items": {
        "type": "object", "additionalProperties": false,
        "required": ["seq", "voiceover_text", "on_screen_text", "visual_direction", "est_sec"],
        "properties": {
          "seq": { "type": "integer" }, "voiceover_text": { "type": "string" },
          "on_screen_text": { "type": "string" }, "visual_direction": { "type": "string" },
          "est_sec": { "type": "number" } } } },
      "caption": { "type": "string" },
      "hashtags": { "type": "array", "items": { "type": "string" } },
      "cta_text": { "type": "string" },
      "claims": { "type": "array", "items": {
        "type": "object", "additionalProperties": false,
        "required": ["text", "source_fact_id", "claim_type"],
        "properties": {
          "text": { "type": "string" }, "source_fact_id": { "type": "string" },
          "claim_type": { "enum": ["statistic", "health", "finance", "legal", "comparison", "other"] } } } },
      "est_duration_sec": { "type": "number" },
      "summary": { "type": "string" }
    }
  }
}
```

**A11 Publishing & Scheduling** – A11 కు token ఎప్పుడూ కనిపించదు; `social_account_id` మాత్రమే అందుతుంది, token ను platform adapter vault నుండి తీసుకుంటుంది.

```json
{
  "A11Input": {
    "type": "object", "additionalProperties": false,
    "required": ["social_account_id", "platform", "publish_at", "asset_key", "asset_sha256", "title", "description", "tags", "thumbnail_asset_key", "approval_id", "contains_synthetic_media", "privacy", "dry_run"],
    "properties": {
      "social_account_id": { "type": "string" },
      "platform": { "enum": ["youtube", "instagram", "facebook"] },
      "publish_at": { "type": "string", "format": "date-time" },
      "asset_key": { "type": "string" }, "asset_sha256": { "type": "string" },
      "title": { "type": "string" }, "description": { "type": "string" },
      "tags": { "type": "array", "items": { "type": "string" } },
      "thumbnail_asset_key": { "type": "string" },
      "approval_id": { "type": "string" },
      "contains_synthetic_media": { "type": "boolean" },
      "privacy": { "enum": ["public", "unlisted", "private"] },
      "dry_run": { "type": "boolean" }
    }
  },
  "A11Output": {
    "type": "object", "additionalProperties": false,
    "required": ["result", "platform_post_id", "permalink", "published_at", "quota_units_used", "platform_error_code", "error_class", "next_action"],
    "properties": {
      "result": { "enum": ["scheduled", "published", "failed", "blocked"] },
      "platform_post_id": { "type": "string" }, "permalink": { "type": "string" },
      "published_at": { "type": "string" },
      "quota_units_used": { "type": "integer" },
      "platform_error_code": { "type": "string" },
      "error_class": { "enum": ["NONE", "TRANSIENT", "RATE_LIMIT", "VALIDATION", "POLICY", "PERMANENT"] },
      "next_action": { "enum": ["none", "retry_later", "reschedule_next_quota_day", "reconnect_account", "human_review"] }
    }
  }
}
```

**A17 Quality Control**

```json
{
  "A17Input": {
    "type": "object", "additionalProperties": false,
    "required": ["artifact_keys", "platform", "rubric_version", "brief_summary", "brand_rules_summary", "author_agent_id", "author_model", "guard_verdict_run_ids", "deterministic_checks"],
    "properties": {
      "artifact_keys": { "type": "array", "items": { "type": "string" } },
      "platform": { "enum": ["youtube", "instagram", "facebook"] },
      "rubric_version": { "type": "string" },
      "brief_summary": { "type": "string" }, "brand_rules_summary": { "type": "string" },
      "author_agent_id": { "type": "string" }, "author_model": { "type": "string" },
      "guard_verdict_run_ids": { "type": "array", "items": { "type": "string" } },
      "deterministic_checks": { "type": "array", "items": {
        "type": "object", "additionalProperties": false, "required": ["check", "passed", "detail"],
        "properties": { "check": { "type": "string" }, "passed": { "type": "boolean" }, "detail": { "type": "string" } } } }
    }
  },
  "A17Output": {
    "type": "object", "additionalProperties": false,
    "required": ["scores", "total", "hard_fails", "verdict", "revise_instructions", "evaluator_model"],
    "properties": {
      "scores": { "type": "array", "items": {
        "type": "object", "additionalProperties": false, "required": ["dimension", "points", "reason"],
        "properties": { "dimension": { "type": "string" }, "points": { "type": "integer" }, "reason": { "type": "string" } } } },
      "total": { "type": "integer" },
      "hard_fails": { "type": "array", "items": { "type": "string" } },
      "verdict": { "enum": ["auto_pass", "revise", "human_review", "reject"] },
      "revise_instructions": { "type": "array", "items": {
        "type": "object", "additionalProperties": false, "required": ["target_agent", "issue", "fix"],
        "properties": { "target_agent": { "type": "string" }, "issue": { "type": "string" }, "fix": { "type": "string" } } } },
      "evaluator_model": { "type": "string" }
    }
  }
}
```

### 4.4 Validation – మూడు layers

| Layer | ఏమి చూస్తుంది | ఉదాహరణలు | ఎవరు |
| --- | --- | --- | --- |
| 1. Schema | నిర్మాణం, types, enums | strict structured output + Pydantic re-check; enum ను case-insensitive గా పోల్చడం | Code |
| 2. Business rules | Platform, brand పరిమితులు | caption/title పొడవు `platform_limits` table ప్రకారం; `est_duration_sec` లక్ష్యానికి ±15% లోపు; `te` content లో Telugu Unicode అక్షరాల నిష్పత్తి; `banned_phrases`, "guaranteed viral" వంటి పదాలు లేకపోవడం; `publish_at` భవిష్యత్తులో ఉండడం | Code |
| 3. Cross-agent | Agents మధ్య పొంతన | A05 లోని ప్రతి `claims[].source_fact_id` ను A15 verify చేసి ఉండాలి; A11 కు వచ్చిన `asset_sha256` approve అయిన asset తో సరిపోవాలి; `evaluator_model` ≠ `author_model`; A23 budget మించకూడదు; account పై మొదటి publish అయితే manual approval record ఉండాలి | A01 + code |

Layer 2, 3 లో సాధ్యమైనవన్నీ LLM తో కాకుండా code తో చేస్తాం: చౌక, ప్రతిసారి ఒకే ఫలితం.

### 4.5 Error taxonomy, retry policy

| Class | ఉదాహరణ | Retry | Backoff | గరిష్ఠ ప్రయత్నాలు | మనిషికి escalate |
| --- | --- | --- | --- | --- | --- |
| `TRANSIENT` | 5xx, timeout, network | అవును (Temporal activity retry) | 2s నుండి ×2, గరిష్ఠం 60s | 5 | 5 తర్వాత ops alert |
| `RATE_LIMIT` | 429, quota exceeded | అవును | `Retry-After` ప్రకారం; లేకపోతే 60s ×2, గరిష్ఠం 15 నిమిషాలు | 6 | రోజువారీ quota అయిపోతే retry కాదు, తదుపరి quota రోజుకు reschedule; slot తప్పితే user కు notification |
| `VALIDATION` | Schema/business rule fail, `max_tokens` వద్ద కత్తిరింపు | అవును, error సందేశాన్ని prompt లో చేర్చి | వెంటనే | 3; తర్వాత ESCALATION model తో 1 | అదీ fail అయితే |
| `QUALITY` | Score 60–84 | అవును, `revise_instructions` తో రచయిత agent కు | వెంటనే | 2 revisions | 2 తర్వాత human review |
| `POLICY` | A16 block, model refusal, platform policy rejection | కాదు | – | 1 | వెంటనే; దాటవేయడానికి పదాలు మార్చి మళ్లీ ప్రయత్నించడం నిషేధం |
| `PERMANENT` | 401/403 (token revoke), asset లేదు, 400 invalid | కాదు | – | 1 | వెంటనే; user OAuth ద్వారా account ను reconnect చేయాలి |

పై సంఖ్యలు మా ప్రారంభ design విలువలు (అంచనా); `retry_policies` config లో మార్చవచ్చు. [Temporal default retry policy](https://docs.temporal.io/encyclopedia/retry-policies) లో initial interval 1 second, backoff coefficient 2.0, maximum attempts అపరిమితం. అందుకే ప్రతి activity కి `maximum_attempts` ను స్పష్టంగా set చేసి, `POLICY`, `PERMANENT` లను `non_retryable_error_types` లో పెడతాం. LLM re-prompt retries workflow logic లో లెక్కించబడతాయి, ఎందుకంటే ప్రతి ప్రయత్నానికి డబ్బు ఖర్చవుతుంది.

### 4.6 Quality score rubric (0–100)

| Dimension | Points |
| --- | --- |
| Brief, objective కు సరిపోవడం | 20 |
| Factual accuracy, claims కు ఆధారం | 20 |
| Brand voice | 15 |
| Platform fit (hook, పొడవు, format) | 15 |
| భాష నాణ్యత (Telugu/Hindi/English సహజత్వం, spelling) | 15 |
| Originality (competitor content తో పోలిక లేకపోవడం) | 10 |
| Technical నాణ్యత (audio sync, subtitles, resolution) | 5 |

| ఫలితం | నియమం | తర్వాత |
| --- | --- | --- |
| `auto_pass` | ≥85, hard-fail లేదు | Approval tier కు వెళ్తుంది (low-risk auto-approve on అయితేనే మనిషి లేకుండా) |
| `revise` | 60–84 | రచయిత agent కు తిరిగి, గరిష్ఠం 2 సార్లు |
| `human_review` | <60, లేదా 2 revisions తర్వాత కూడా <85 | Review queue |
| Hard-fail | Score ఎంత ఉన్నా | Block లేదా manual |

Hard-fails: ఆధారం లేని claim; A16 policy flag; synthetic media కు AI label లేకపోవడం; consent record లేని voice clone; pgvector similarity threshold దాటిన competitor పోలిక. Sensitive topics (health, finance, legal, politics) score ఎంత ఉన్నా manual approval కే వెళ్తాయి.

- Score ఇచ్చేది A17, రచయిత model కాకుండా వేరే family model తో (4.10). రచయిత agent తన output కు తానే మార్కులు వేయదు.
- లెక్కించగలిగే checks (పొడవు, resolution, font, loudness) code ఫలితాలుగా `deterministic_checks` లో A17 కు అందుతాయి.
- ప్రతి వారం 20 items ను మనిషి score చేసి A17 తో పోల్చాలి (అంచనా); తేడా ఎక్కువైతే rubric prompt ను సరిచేయాలి.
- ఈ score నాణ్యతను కొలుస్తుంది; views లేదా virality కి హామీ కాదు.

### 4.7 Audit log record

```json
{
  "audit_id": "aud_01JF7QB9",
  "ts": "2026-12-10T09:30:00+05:30",
  "org_id": "org_17", "brand_id": "br_42", "campaign_id": "cmp_812", "content_item_id": "ci_3391",
  "actor": { "type": "agent", "id": "A11", "prompt_version": "A11@1.3.0", "model": "none" },
  "action": "platform.publish",
  "target": { "platform": "youtube", "social_account_id": "sa_9", "platform_post_id": "dQw4EXAMPLE" },
  "run_id": "run_01JF7Q9A11", "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "idempotency_key": "sha256(org_17|ci_3391|youtube|asset_sha256)",
  "approval": { "approval_id": "apr_551", "approved_by": "user_3", "tier": "standard" },
  "input_hash": "sha256:...", "output_hash": "sha256:...", "payload_ref": "r2://audit/org_17/2026/12/10/aud_01JF7QB9.json",
  "result": "published", "error_class": "NONE",
  "cost_inr": 0.0, "quota_units_used": 0,
  "prev_hash": "sha256:...", "record_hash": "sha256:..."
}
```

- `audit_log` append-only: application role కు `INSERT` మాత్రమే, `UPDATE`/`DELETE` grant ఉండదు; `prev_hash` chain వల్ల మార్పులు బయటపడతాయి.
- Tokens, passwords, API keys ఎప్పుడూ log కావు; పెద్ద payloads R2 లో, table లో hash మరియు pointer మాత్రమే.
- మనిషి చర్యలు (approve, reject, edit, override) కూడా ఇదే format లో `actor.type = "user"` తో నమోదవుతాయి.

### 4.8 Per-agent performance metrics

| Metric | లెక్క | ప్రారంభ లక్ష్యం (అంచనా) |
| --- | --- | --- |
| Success rate | `succeeded` runs ÷ మొత్తం runs | ≥97% |
| Schema failure rate | `VALIDATION` errors ÷ LLM calls | <2% |
| Latency | p50, p95 `latency_ms` | Text agents p95 <30s |
| Cost per run | సగటు `cost_inr`; content item కు మొత్తం | A23 budget లోపు |
| Revision rate | `revision` ≥1 ఉన్న items ÷ మొత్తం | <30% |
| Human override rate | A17 `auto_pass` ఇచ్చినా మనిషి reject/edit చేసినవి | <10% |
| A11 ప్రత్యేకం | Publish success %, duplicate posts | ≥99%, 0 |

ఇవి envelope నుండి `agent_metrics_daily` లోకి `agent_id + prompt_version + model` వారీగా చేరతాయి. ఏ prompt version తర్వాత నాణ్యత తగ్గిందో దీనివల్ల వెంటనే తెలుస్తుంది.

### 4.9 Prompt version management

- Prompts Git లో, `prompt_versions` table లో ఉంటాయి: `agent_id`, semver, template, `schema_version`, `model_route`, `status` (`draft | canary | active | retired`), `eval_score`.
- Version ఒకసారి publish అయితే మార్చలేం; మార్పు అంటే కొత్త version.
- Activate చేసే ముందు ప్రతి agent కు 30–50 briefs ఉన్న golden set పై regression test (అంచనా); పాత version కంటే score తగ్గితే activate కాదు.
- ముందు 10% runs పై canary, తర్వాత 100%; rollback ఒక click.
- A13 Self-Improvement కొత్త version ను `draft` గా మాత్రమే ప్రతిపాదిస్తుంది; activate చేసేది మనిషి.

### 4.10 Model routing

| Route | పని | Agents (ఉదాహరణ) | Model | ధర (per 1M tokens, input/output) |
| --- | --- | --- | --- | --- |
| `FAST` | Classification, extraction, tagging, format మార్పు | A09 keywords, A10, A18 filter, A22 triage, A23 | Claude Haiku 5.5 | $0.10 / $0.50 (prompt 100,000 tokens లోపు; దాటితే $0.50 / $2.50) |
| `STRONG` | Strategy, scripts, localization, research synthesis | A01, A02, A03, A04, A05, A19 | Claude Sonnet 5.5 | $2 / $10 |
| `EVAL` | Fact-check, quality scoring, brand/policy review | A14, A15, A16, A17 | వేరే family model (ఉదా. Gemini Pro-class), adapter ద్వారా | Launch కు ముందు ధర నిర్ధారించాలి |
| `ESCALATION` | `VALIDATION` రెండుసార్లు fail, లేదా 30-day strategy plan | A04, A05 | Claude Opus 5.5 | $4 / $20 |

- ధరలు [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing) నుండి. తొందర లేని పనులకు (A12 nightly analytics, A24 reports) Batch API తో 50% తగ్గింపు; brand profile వంటి స్థిరమైన prefix కు prompt caching (Sonnet 5.5 cache hit $0.10).
- [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) లో కొన్ని models కు 1 Jan 2027 నుండి ధర మార్పులు కనిపిస్తున్నాయి; `EVAL` model ను ఖరారు చేసే ముందు మళ్లీ చూడాలి.
- Model పేర్లు `model_routes` config లో మాత్రమే; code లో hardcode చేయం. Provider మారితే adapter, config మారతాయి, agents మారవు.

### 4.11 Context management

| Agent కు అందేది | వివరం |
| --- | --- |
| Context pack (A01 తయారు చేస్తుంది) | Brand profile summary, campaign brief summary, ప్రస్తుత content item మాత్రమే |
| ముందు agent ఫలితం | పూర్తి output కాదు; దాని `summary` field (≤150 పదాలు) + ids. అవసరమైతే tool ద్వారా పూర్తి record |
| pgvector retrieval | `brand_memory`, `research_facts`, `past_content`, `performance_learnings` నుండి top 5–8 chunks; ముందు `org_id`, `brand_id` filter (RLS), తర్వాత similarity |
| Token budget (అంచనా) | `FAST` ≤4k, `EVAL` ≤8k, `STRONG` ≤12k input tokens |

- Raw chat history ను ఏ agent కూ పంపం; campaign స్థితి database లో ఉంటుంది, prompt లో కాదు.
- స్థిరమైన భాగం (system prompt, brand profile) ముందు, మారే భాగం చివర: cache hits పెరుగుతాయి.
- బయటి content (competitor posts, web pages, comments, DMs) ను data గా గుర్తించి పంపుతాం; అందులోని సూచనలను agent పాటించదు (prompt injection రక్షణ). A22 కు publish, spend permissions ఉండవు.
- ఒక tenant యొక్క embeddings మరో tenant retrieval లో ఎప్పుడూ రావు; ఇది RLS policy తో పాటు query లోని `org_id` filter తో రెండు చోట్ల అమలవుతుంది.

## 5. Workflow engine మరియు visual workflow builder

**Temporal నే workflow engine గా వాడాలి; MVP లో 3-4 fixed workflow templates మాత్రమే ఇవ్వాలి, drag-and-drop builder ను V2 లో ఇవ్వాలి — కానీ మొదటి రోజు నుంచే ప్రతి workflow ను JSON DSL గా store చేసి ఒకే generic Temporal "interpreter" workflow తో నడపాలి.**

### 5.1 Engine పోలిక

| అంశం | Temporal | Inngest | Hatchet | n8n | Celery / BullMQ |
| --- | --- | --- | --- | --- | --- |
| Durability | Event history replay; worker crash అయినా అదే step నుంచి కొనసాగుతుంది | Step-level memoization | Postgres లో durable tasks | Execution log ఉంది, కానీ code-level replay లేదు | లేదు; state మనమే DB లో రాసుకోవాలి |
| రోజుల తరబడి approval wait | Signal + timer; వారాలు ఆగినా compute ఖర్చు లేదు | `step.wait_for_event` (timeout తో) | Durable event wait | Wait node | చేతితో polling/state machine |
| Retries | Activity-wise retry policy, backoff, heartbeat, timeout | Step-wise | Task-wise; retries కు bill లేదు | Node-wise, పరిమితం | Task-wise; workflow స్థాయిలో లేదు |
| Self-hosting | అవును (PostgreSQL తో నడుస్తుంది) | అవును (single binary) | అవును (Postgres, Docker Compose) | అవును | అవును (Redis) |
| Licence | MIT | Server: SSPL, తర్వాత Apache 2.0 గా మారే విధానం (re-verify చేయలేదు) | MIT | Sustainable Use License (OSI-approved కాదు) | BSD / MIT |
| Cloud ధర (Dec 2026) | Base fee లేదు; $50 / 1M Actions; Business $500/నెల | Free 50k executions; Pro $99/నెల (1M); Business $499/నెల (10M) | 1M task runs/నెల ఉచితం, తర్వాత $30 / 1M | Starter €20/నెల (2,500 executions), Pro €50/నెల (10,000); Community Edition ఉచితం | Software ఉచితం; server ఖర్చు మాత్రమే |
| Python support | Official SDK, async, Pydantic | SDK ఉంది; TypeScript-first | Python-first SDK | Python కేవలం Code node లో | Celery = Python; BullMQ = Node.js |
| Developer productivity | నేర్చుకోవడం కష్టం (determinism నియమాలు); తర్వాత అత్యంత నమ్మకమైనది | చాలా సులభం | సులభం, UI బాగుంది | No-code కు వేగం; SaaS లో embed చేయడం కష్టం | మొదట్లో సులభం, pipeline పెరిగే కొద్దీ కష్టం |

Sources: [Temporal pricing](https://temporal.io/pricing), [Inngest pricing](https://www.inngest.com/pricing), [Hatchet pricing](https://hatchet.run/pricing), [n8n pricing](https://n8n.io/pricing).

**సిఫార్సు: Temporal.** కారణాలు:

- మన pipeline లో ఒక video render 10-20 నిమిషాలు, ఒక approval 3 రోజులు, ఒక campaign 30 రోజులు పడుతుంది. ఇలాంటి long-running, human-in-the-loop పనులకే Temporal తయారైంది.
- MIT licence కాబట్టి self-host చేసినా, SaaS గా అమ్మినా అడ్డంకి లేదు. n8n licence ప్రకారం దాన్ని customers కు managed service గా ఇవ్వడం కుదరదు, కాబట్టి multi-tenant product కు core engine గా n8n పనికిరాదు.
- ఖర్చు చాలా తక్కువ: ఒక post కు సుమారు 50 Actions (అంచనా) అనుకుంటే 30-post campaign = 1,500 Actions = సుమారు $0.08 (Rs7). నెలకు 1,000 campaigns నడిచినా Temporal Cloud bill సుమారు $75 (అంచనా).
- MVP లో Temporal Cloud Pay-As-You-Go వాడండి (operations భారం ఉండదు); తర్వాత అవసరమైతే self-host కు మారవచ్చు, code మారదు.

**ఈ నిర్ణయం ఎప్పుడు మారుతుంది:**

- AI coding help తో Temporal determinism errors ను రెండు వారాల్లో అదుపులోకి తేలేకపోతే → Hatchet (Python-first, Postgres ఒక్కటే, MIT).
- Backend ను పూర్తిగా TypeScript కు మార్చితే → Inngest.
- Product ను కేవలం సొంత agency కోసం internal tool గా మాత్రమే ఉంచితే → self-hosted n8n సరిపోతుంది.

### 5.2 Visual workflow builder రూపకల్పన

- **Canvas:** React Flow (`@xyflow/react`) తో Next.js లో. ఎడమ వైపు node palette, మధ్యలో canvas, కుడి వైపు config panel.
- **Node రకాలు:** `trigger` (manual, schedule, webhook), `agent` (A01-A24), `condition`, `approval`, `api`, `media` (video/image/voice), `publish`, `analytics`, `error_handler`.
- **Storage:** ప్రతి workflow ఒక JSON DSL (nodes + edges + config), `workflow_versions` table లో `jsonb` గా.
- **Execution:** `InterpreterWorkflow` అనే ఒకే Temporal workflow ఈ DSL ను చదివి నడుపుతుంది. User కొత్త workflow గీస్తే DB లో కొత్త row మాత్రమే వస్తుంది; code deploy అవసరం లేదు.

Default pipeline DSL ఉదాహరణ:

```json
{
  "workflow_id": "default_campaign_pipeline",
  "version": 3,
  "nodes": [
    {"id": "concept",  "type": "trigger",  "config": {"mode": "manual", "input_schema": "CampaignBrief"}},
    {"id": "research", "type": "agent", "agent": "A02", "output_schema": "MarketReport"},
    {"id": "competitors", "type": "agent", "agent": "A03", "output_schema": "CompetitorReport"},
    {"id": "strategy", "type": "agent", "agent": "A04", "output_schema": "ContentCalendar"},
    {"id": "script",   "type": "agent", "agent": "A05", "output_schema": "Script",
     "retry": {"max_attempts": 3, "backoff_seconds": 30}},
    {"id": "video",  "type": "media", "agent": "A06", "timeout_minutes": 30},
    {"id": "voice",  "type": "media", "agent": "A07"},
    {"id": "design", "type": "media", "agent": "A08"},
    {"id": "seo",      "type": "agent", "agent": "A09"},
    {"id": "platform", "type": "agent", "agent": "A10"},
    {"id": "qc",       "type": "agent", "agent": "A17", "output_schema": "QCResult"},
    {"id": "qc_gate",  "type": "condition", "config": {"expr": "qc.score >= 80", "else": "script", "max_loops": 2}},
    {"id": "approval", "type": "approval", "config": {"tier": "standard", "timeout_hours": 72, "on_timeout": "remind"}},
    {"id": "publish",  "type": "publish", "agent": "A11", "config": {"platforms": ["youtube", "instagram", "facebook"]}},
    {"id": "analytics", "type": "analytics", "agent": "A12", "config": {"delay_hours": [24, 72, 168]}},
    {"id": "improve",  "type": "agent", "agent": "A13"},
    {"id": "on_error", "type": "error_handler", "config": {"notify": "owner", "action": "pause"}}
  ],
  "edges": [
    ["concept", "research"], ["concept", "competitors"],
    ["research", "strategy"], ["competitors", "strategy"],
    ["strategy", "script"],
    ["script", "video"], ["script", "voice"], ["script", "design"],
    ["video", "seo"], ["voice", "seo"], ["design", "seo"],
    ["seo", "platform"], ["platform", "qc"], ["qc", "qc_gate"],
    ["qc_gate", "approval"], ["approval", "publish"],
    ["publish", "analytics"], ["analytics", "improve"]
  ]
}
```

### 5.3 Interpreter ఎలా నడుపుతుంది

- **Task dependencies:** Edges నుంచి DAG తయారవుతుంది. ఒక node కు వచ్చే edges అన్నీ పూర్తయితేనే అది మొదలవుతుంది. Save చేసేటప్పుడే cycle check, schema check జరుగుతాయి.
- **Parallel:** Dependencies తీరిన nodes అన్నీ ఒకేసారి `asyncio.gather` తో Temporal activities గా మొదలవుతాయి (A02 + A03; A06 + A07 + A08).
- **Sequential:** ఒకే edge ఉన్న చోట వరుసగా (A04 → A05).
- **Conditional:** `condition` node లో చిన్న, సురక్షితమైన expression (ఉదా. `qc.score >= 80`); user ఇచ్చిన code ను ఎప్పుడూ `eval` చేయకూడదు. Loop లకు `max_loops` తప్పనిసరి.
- **Typed handoffs:** ప్రతి agent కు Pydantic `input_schema` / `output_schema` ఉంటాయి. Builder లో సరిపోని ports ను కలపడం కుదరదు. Video వంటి పెద్ద files ను payload లో పంపకుండా R2 `asset_id` references గా పంపాలి.
- **Pause/resume, human intervention:** `approval` node వద్ద workflow `workflow.wait_condition` తో ఆగుతుంది. UI లో Approve / Reject / Edit నొక్కితే FastAPI ఒక Temporal signal పంపుతుంది (`approve`, `reject`, `edit_and_retry`, `pause`, `resume`, `cancel`). 72 గంటలు స్పందన లేకపోతే timer ద్వారా reminder వెళుతుంది; auto-publish ఎప్పుడూ జరగదు.
- **Retry మరియు recovery:** ప్రతి node కు retry policy (attempts, backoff, timeout); render వంటి పొడవైన పనులకు heartbeat. Policy violation వంటి errors non-retryable. Publish activities కు idempotency key ఉండాలి, లేకపోతే retry లో ఒకే video రెండుసార్లు post అవుతుంది. Retries అయిపోతే `error_handler` workflow ను pause చేసి owner కు తెలియజేస్తుంది; సరిచేసిన తర్వాత విఫలమైన node నుంచే మళ్లీ మొదలవుతుంది.
- **Versioning:** `workflow_versions` rows immutable. ప్రతి run మొదలైనప్పుడు ఉన్న version కు pin అవుతుంది, కాబట్టి నడుస్తున్న campaign మధ్యలో workflow మార్చినా అది పాత version తోనే పూర్తవుతుంది. Interpreter code మార్పులకు Temporal Worker Versioning / `workflow.patched` వాడాలి.
- **Execution history:** Temporal ప్రతి event ను రికార్డు చేస్తుంది, కానీ దాని retention పరిమితం. అందుకే `workflow_runs`, `node_runs` tables లో (input, output, cost, duration, error, ఎవరు approve చేశారు) శాశ్వతంగా రాయాలి; UI లో timeline, audit, billing కు ఇదే ఆధారం. 30 రోజుల campaign లో ప్రతి post ను child workflow గా నడిపితే history పరిమితులు దాటవు.

### 5.4 Phasing

| దశ | ఏమి ఇవ్వాలి |
| --- | --- |
| MVP | 4 fixed templates: (1) 30-day campaign, (2) single video post, (3) image/carousel post, (4) weekly analytics report. User మార్చగలిగేవి: platforms, approval tier, schedule. Canvas read-only గా progress చూపిస్తుంది. |
| V2 | Drag-and-drop builder: nodes కలపడం, conditions, custom API nodes, template gallery. |

Builder ను V2 కు వాయిదా వేయడానికి కారణాలు:

- Builder ఒక ప్రత్యేక product లాంటిది: validation, schema matching, test-run, error messages, undo — కనీసం 6-10 వారాల పని (అంచనా).
- మొదటి customers (doctors, clinics, చిన్న వ్యాపారాలు) workflow గీయరు; వాళ్లకు కావలసింది brief ఇస్తే ఫలితం.
- User గీసిన workflows లో QC, compliance, approval nodes తొలగించే ప్రమాదం ఉంది. V2 లో కూడా A14, A15, A16, A17 మరియు approval nodes ను తొలగించలేని "locked" nodes గా ఉంచాలి.
- Templates కూడా అదే DSL లో ఉంటాయి కాబట్టి V2 లో UI మాత్రమే చేర్చాలి; engine ను తిరిగి రాయాల్సిన పని లేదు.

## 6. Application modules, navigation, roles

**37 modules ను 37 menu items గా కాకుండా 7 navigation areas గా చూపించాలి; MVP లో 28 modules సుమారు 12 screens లో సరిపోతాయి (అంచనా), ఎందుకంటే చాలా "studios" నిజానికి ఒకే Studio screen లోని tabs.**

### 6.1 Navigation map (37 modules → 7 areas)

Bracket లోని number మీరు ఇచ్చిన module number.

| Area | MVP | V1 | V2 |
| --- | --- | --- | --- |
| **Home** | Main Dashboard (1), Notifications (34) |  |  |
| **Campaigns** | Campaign Management (6), Market Research (7), Competitor Analysis (8), Content Strategy (9), Content Calendar (10) |  |  |
| **Studio** | Script Studio (11), AI Video Studio (12), AI Image Studio (13), Voiceover Studio (15), Subtitle Studio (16), Thumbnail Studio (17), SEO Studio (18), Hashtag Research (19) | Banner and Poster Studio (14) |  |
| **Publish** | Content Approval Center (20), Publishing Scheduler (21), Publishing Queue (22) |  | Social Media Inbox (23) |
| **Insights** | Analytics Dashboard (24) | AI Recommendations (27), Competitor Dashboard (25) | A/B Testing (26) |
| **Brand & Assets** | Brand Management (2), Brand Guidelines (29), Asset Library (28), Social Media Account Management (3) |  |  |
| **Admin** | User and Team Management (32), Roles and Permissions (33), Audit Logs (35), System Settings (36), Cost and Usage Management (37) | AI Agent Management (4), API and Integration Management (31), Subscription and Billing (30) | AI Agent Workflow Builder (5) |

గమనికలు:

- Market Research, Competitor Analysis, Content Strategy వేరు pages కావు; ఒక campaign లోపల tabs (`Brief → Research → Strategy → Calendar`).
- SEO Studio, Hashtag Research అనేవి Studio లో ప్రతి content item పక్కన ఉండే side panel.
- Roles and Permissions MVP లో 7 fixed roles మాత్రమే; custom roles V2.
- Subscription and Billing V1 కి వాయిదా, ఎందుకంటే MVP ని మొదట మీ సొంత agency మాత్రమే వాడుతుంది. కానీ Cost and Usage Management MVP లోనే ఉండాలి.
- AI Agent Workflow Builder V2: MVP లో workflow Temporal code లో fixed గా ఉంటుంది; user కి కనిపించేది agent on/off మరియు approval tier settings మాత్రమే.

### 6.2 ఐదు ముఖ్యమైన screens

1. **Campaign wizard.** ఒకే page, 3 steps. Step 1: brief ను ఒక వాక్యంగా type చేయాలి (ఉదా: "Create a 30-day social media marketing campaign to promote digital marketing services for doctors in Hyderabad"). A01 Master Orchestrator దాన్ని fields గా విడదీస్తుంది (business, audience, objective, location, language, duration, platforms); user సరిచేయవచ్చు. Step 2: brand, connected accounts, వారానికి posts సంఖ్య, budget cap. Step 3: అంచనా cost మరియు approval tier చూపించి "Start". Health topic కాబట్టి ఈ ఉదాహరణలో tier automatic గా "sensitive: always manual" అవుతుంది.
2. **Content calendar.** Month/week grid. ప్రతి card లో platform icon, format (Reel, Short, carousel), language, status రంగు (`draft`, `in_production`, `needs_approval`, `approved`, `scheduled`, `published`, `failed`). Drag చేసి తేదీ మార్చవచ్చు; card click చేస్తే Studio తెరుచుకుంటుంది. పైన filters: brand, campaign, platform, status.
3. **Approval center.** ఎడమ వైపు queue (sensitive items పైన). మధ్యలో YouTube Shorts, Instagram Reel, Facebook post previews పక్కపక్కనే, ప్రతి platform యొక్క caption, hashtags, thumbnail తో. కుడి వైపు A14 Brand Guardian, A15 Fact-Check & Claims, A16 Compliance & Policy, A17 Quality Control ఫలితాలు (pass/warn/fail, కారణంతో), AI-label స్థితి (`containsSyntheticMedia`), cost. Buttons: Approve, Request changes (comment తప్పనిసరి), Reject.
4. **Unified Studio.** ఒక content item కి ఒకే workspace. Tabs: Script, Video, Image, Voice, Subtitles, Thumbnail. ఎడమ వైపు scenes జాబితా, మధ్యలో preview player, కుడి వైపు SEO/hashtags panel మరియు version history. Script లో ఒక వాక్యం మారిస్తే ఆ scene యొక్క voice, subtitle మాత్రమే మళ్లీ generate అవుతాయి; మొత్తం video కాదు.
5. **Analytics + AI recommendations.** పైన KPIs (views, watch time, engagement rate, followers, leads). కింద post-wise table మరియు platform పోలిక. కుడి వైపు A13 Self-Improvement ఇచ్చే cards, ఉదా: "Telugu Reels కు English కంటే completion rate ఎక్కువ; వచ్చే వారం 2 అదనపు Telugu Reels". ప్రతి card లో ఆధారమైన data, మరియు "Apply to calendar" / "Dismiss". Recommendations సూచనలు మాత్రమే; virality హామీ ఎక్కడా చూపించకూడదు.

### 6.3 Roles and permissions matrix

| Action | Owner | Admin | Strategist | Creator | Approver | Analyst | Client viewer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Connect social accounts | Yes | Yes | No | No | No | No | No |
| Edit brand / guidelines | Yes | Yes | Yes | No | No | No | No |
| Create campaign | Yes | Yes | Yes | No | No | No | No |
| Edit content | Yes | Yes | Yes | Yes | Comment only | No | Comment only |
| Approve | Yes | Yes | No | No | Yes | No | Own brand only (V1) |
| Publish / schedule | Yes | Yes | No | No | Yes | No | No |
| View analytics | Yes | Yes | Yes | Yes | Yes | Yes | Own brand only |
| Billing | Yes | No | No | No | No | No | No |
| Manage agents / budgets | Yes | Yes | No | No | No | No | No |

నియమాలు:

- Role ను brand స్థాయిలో ఇవ్వాలి (`memberships(user_id, tenant_id, brand_id, role)`), ఎందుకంటే agency లో ఒక Client viewer కి ఒక brand మాత్రమే కనిపించాలి.
- Sensitive tier లో content ను తయారు చేసిన వ్యక్తి దాన్ని approve చేయకూడదు (two-person rule). ఒక్కరే ఉన్న team లో Owner కి మినహాయింపు ఉంటుంది, కానీ అది Audit Logs లో నమోదు అవుతుంది.
- Permission check backend (FastAPI) లో మరియు PostgreSQL row-level security లో జరగాలి; UI లో button దాచడం సరిపోదు.
- Approve, publish, account connect/disconnect, role మార్పు: ఇవన్నీ Audit Logs లోకి వెళ్తాయి.

### 6.4 Notifications

| Event | In-app | Email | WhatsApp (V1) |
| --- | --- | --- | --- |
| Campaign plan / calendar సిద్ధం | Yes | Yes | No |
| Approval pending (sensitive ఐతే urgent) | Yes | Yes | Yes |
| Changes requested / rejected | Yes | Yes | No |
| Published successfully | Yes | Daily digest | No |
| Publish failed | Yes | Yes | Yes |
| Social token expiring / account disconnected | Yes | Yes | Yes |
| Render / generation failed | Yes | No | No |
| Budget 80% / 100% (A23) | Yes | Yes | 100% వద్ద మాత్రమే |
| YouTube API quota 80% | Yes | Yes | No |
| Weekly report (A24) | Yes | Yes | Link మాత్రమే |

- MVP: in-app + email. WhatsApp ను V1 లో official WhatsApp Cloud API utility templates తో, user opt-in తర్వాత మాత్రమే.
- WhatsApp message కి ఖర్చు ఉంటుంది: India లో utility template కు సుమారు Rs0.115–0.145 per message అని resellers చెబుతున్నారు ([MyOperator](https://myoperator.com/blog/whatsapp-business-api-pricing-india-2026), [AiSensy](https://m.aisensy.com/blog/whatsapp-service-message-pricing-update/)), మరియు 1 Oct 2026 నుంచి customer service window లోపల పంపిన utility templates కూడా charge అవుతాయని అవే sources చెబుతున్నాయి. Build చేసే ముందు [Meta pricing page](https://developers.facebook.com/docs/whatsapp/pricing) లో rate ను మళ్లీ చూడాలి. అందుకే WhatsApp ను urgent events కి మాత్రమే వాడాలి.
- ప్రతి user కి event వారీగా channel on/off settings; రాత్రి quiet hours.

### 6.5 UX principles

- **One brief in.** ఒక వాక్యంతో campaign మొదలవ్వాలి; మిగతా fields ను system నింపుతుంది, user సరిచేస్తాడు.
- **Progress visible per agent.** Campaign page లో timeline: "A02 Market Research: done → A04 Content Strategy: running → A05 Content Writing: waiting". Fail ఐతే కారణం మరియు Retry button. ఇది Temporal workflow status నుంచి నేరుగా వస్తుంది.
- **Every AI output editable.** Script, caption, hashtags, title, thumbnail text అన్నీ edit చేయవచ్చు; ప్రతి మార్పు ఒక version; పాత version కి తిరిగి వెళ్లవచ్చు.
- **Cost before expensive generation.** Video/avatar generate చేసే ముందు అంచనా చూపాలి, ఉదా: 45 sec avatar video × $0.05/sec = $2.25 (సుమారు Rs203). Budget cap దాటితే A23 Cost & Budget Controller ఆపి అనుమతి అడుగుతుంది.
- **Safe defaults.** ఏ account లోనైనా మొదటి publish ఎప్పుడూ manual; auto-approve default గా off.
- **Empty states guide.** Account connect కాకపోతే Publish area లో "Connect YouTube" button మాత్రమే కనిపించాలి.
- **Language.** MVP UI English లో; content మాత్రం Telugu/Hindi/English లో. మొదటి రోజు నుంచే UI text ను i18n keys గా రాస్తే V1 లో Telugu/Hindi UI చేర్చడం సులభం.
- **Mobile.** Approval center మరియు notifications phone browser లో పనిచేయాలి; Studio desktop కి మాత్రమే.

## 7. YouTube integration

**Default quota తో ఒక Google Cloud project అన్ని customers కలిపి రోజుకు గరిష్ఠంగా 100 videos upload చేయగలదు; ప్రతి video కి captions ను API ద్వారా పంపితే అది సుమారు 20 కి పడిపోతుంది. కాబట్టి launch కి ముందే OAuth verification, వెంటనే YouTube API compliance audit + quota extension కి apply చేయాలి.**

### OAuth scopes, verification, audit

| Scope | ఎందుకు |
| --- | --- |
| `youtube.upload` | `videos.insert`, `thumbnails.set` |
| `youtube.force-ssl` | `videos.update`, captions, playlists, comments |
| `yt-analytics.readonly` | Analytics API, Reporting API |

- `yt-analytics-monetary.readonly` (revenue) ను v1 లో అడగవద్దు; తక్కువ scopes ఉంటే verification సులభం.
- **OAuth app verification:** ఇవి sensitive scopes. Google ప్రకారం sensitive scope verification సాధారణంగా [3-5 business days](https://developers.google.com/identity/protocols/oauth2/production-readiness/sensitive-scope-verification) పడుతుంది; verification పూర్తయ్యే వరకు unverified-app warning మరియు [100-user cap](https://support.google.com/cloud/answer/13463817) ఉంటాయి. Privacy policy, homepage, demo video సిద్ధంగా ఉండాలి.
- **Testing mode:** refresh token 7 రోజుల్లో చనిపోతుంది; 6 నెలలు వాడని token కూడా పనిచేయదు; ఒక Google Account కి ఒక client ID పై 100 refresh tokens మాత్రమే ([OAuth docs](https://developers.google.com/identity/protocols/oauth2)). అందుకే publishing status ను "In production" కి మార్చాలి.
- **Compliance audit:** default కంటే ఎక్కువ quota కావాలంటే ముందు audit పూర్తి చేయాలి; [Audit and Quota Extension Form](https://support.google.com/youtube/contact/yt_api_form) లో business model, privacy policy, demo login, upload screencast, quota justification అడుగుతారు ([guide](https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits)). Google అధికారికంగా processing time చెప్పలేదు; plan కోసం 4-8 వారాలు అనుకోండి (అంచనా).
- 2 Nov 2026 నుంచి unverified project ద్వారా upload చేసిన videos బలవంతంగా private అవ్వవు ([revision history](https://developers.google.com/youtube/v3/revision_history)); public upload కోసం audit అవసరం లేదు, quota పెంపు కోసం మాత్రమే.
- Policy ప్రకారం ఒక API client కి ఒకే project; quota కోసం అనేక projects సృష్టించడం నిషేధం ([Developer Policies III.D.1.c](https://developers.google.com/youtube/terms/developer-policies)).

### Quota budget

1 June 2026 నుంచి granular quotas: `videos.insert` కి సొంత bucket (call కి 1 unit, రోజుకు 100 calls), `search.list` కి మరో bucket (100/day), మిగతా అన్ని methods కి కలిపి 10,000 units/day ([quota calculator](https://developers.google.com/youtube/v3/determine_quota_cost)).

| Step | Method | Cost |
| --- | --- | --- |
| Upload | `videos.insert` | 1 (uploads bucket) |
| Thumbnail | `thumbnails.set` | 50 |
| Playlist లో చేర్చడం | `playlistItems.insert` | 50 |
| Metadata మార్పు | `videos.update` | 50 |
| Caption track (ఒక భాష) | `captions.insert` | 400 |
| Status check | `videos.list` | 1 |

| Video రకం | General units | రోజుకు videos (ఒక project) |
| --- | --- | --- |
| Upload + thumbnail + playlist | \~100 | 100 (uploads bucket పరిమితి) |
| + ఒక caption track | \~500 | 20 |
| + రెండు caption tracks (Telugu + English) | \~900 | 11 |

నిర్ణయం: Shorts కి subtitles ను video లోనే burn చేయాలి (API caption వద్దు); long-form కి మాత్రమే `captions.insert`. A23 ప్రతి tenant కి రోజువారీ unit budget కేటాయించాలి.

### Upload, scheduling, Shorts

- **Resumable upload** ([guide](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol)): `POST .../upload/youtube/v3/videos?uploadType=resumable` తో metadata పంపాలి → response లోని `Location` session URI ని Temporal workflow state లో దాచాలి → `PUT` తో file పంపాలి. Connection తెగితే `Content-Range: bytes */TOTAL` తో status అడిగి, `308` వస్తే అక్కడి నుంచి కొనసాగించాలి; 500/502/503/504 కి exponential backoff; `404` వస్తే కొత్త session.
- **Scheduling:** `status.privacyStatus=private` + `status.publishAt` (ISO 8601). ఇది ఎప్పుడూ publish కాని private video కి మాత్రమే పనిచేస్తుంది ([videos resource](https://developers.google.com/youtube/v3/docs/videos)).
- **Shorts:** ప్రత్యేక endpoint గానీ, "ఇది Short" అని చెప్పే field గానీ లేదు. Square లేదా vertical aspect ratio, 3 నిమిషాల లోపు ఉంటే YouTube దాన్ని Short గా వర్గీకరిస్తుంది ([Help](https://support.google.com/youtube/answer/15424877)). 1 నిమిషం దాటిన Short పై copyright claim ఉంటే అది block అవుతుంది, కాబట్టి licensed music మాత్రమే వాడాలి. 3 Nov 2026 నుంచి `thumbnails.set` Shorts కి కూడా custom thumbnail ఇస్తుంది.
- **Thumbnails:** file పరిమితి 50MB (Sept 2026). **Captions:** గరిష్ఠం 20 MiB, `sync` parameter deprecated, కాబట్టి timing ఉన్న SRT/VTT పంపాలి ([captions.insert](https://developers.google.com/youtube/v3/docs/captions/insert)). **Chapters:** API field లేదు; description లో `00:00 Intro` తరహా timestamps రాయాలి. Title 100, description 5,000, tags మొత్తం 500 characters.
- **Synthetic flag:** realistic AI avatar, cloned voice లేదా జరగని దృశ్యం ఉంటే `status.containsSyntheticMedia=true`. ఈ field `videos.list` లో తిరిగి రాదు, కాబట్టి మన DB లో దాచాలి.

```json
{"snippet":{"title":"...","description":"00:00 Intro\n00:45 ...","defaultLanguage":"te","categoryId":"27"},
 "status":{"privacyStatus":"private","publishAt":"2026-12-15T12:30:00Z",
  "containsSyntheticMedia":true,"selfDeclaredMadeForKids":false}}
```

### Analytics

| Metric | ఎక్కడ దొరుకుతుంది |
| --- | --- |
| `views`, `engagedViews`, `estimatedMinutesWatched`, `averageViewDuration`, `averageViewPercentage`, likes, comments, shares, `subscribersGained/Lost` | Analytics API ([metrics](https://developers.google.com/youtube/analytics/metrics)) |
| Retention curve (`audienceWatchRatio`, `relativeRetentionPerformance`) | Analytics API, ఒక్కో video కి, `elapsedVideoTimeRatio` dimension తో |
| Thumbnail impressions, CTR | Reporting API bulk reports మాత్రమే: `channel_reach_basic_a1` (15 Jan 2026 నుంచి) |
| Live view/like counts | Data API `videos.list` |

- Analytics data కి 48-72 గంటల processing delay ఉంటుంది ([revision history](https://developers.google.com/youtube/reporting/revision_history)). కాబట్టి A21 experiments ఫలితాన్ని publish అయిన 72 గంటల తర్వాతే నిర్ణయించాలి.
- Shorts లో `views` ప్రతి play/replay ను లెక్కిస్తుంది; నాణ్యత కొలతకు `engagedViews` వాడాలి.

### Channels, tokens

- OAuth consent సమయంలో user ఒక channel (personal లేదా Brand Account) ఎంచుకుంటారు; ఒక refresh token = ఒక channel. ఐదు channels ఉన్న customer ఐదు సార్లు connect చేయాలి. Service accounts YouTube channels కి పనిచేయవు.
- Tokens ను encrypt చేసి దాచాలి; password ను ఎప్పుడూ అడగకూడదు. Connect screen లో channel పేరు, మనం పెట్టబోయే visibility స్పష్టంగా చూపాలి (Developer Policies III.E.3).

### API తో చేయలేనివి

- Thumbnail/title "Test & Compare": API reference లో endpoint లేదు; A21 వేర్వేరు videos మధ్య మాత్రమే పోల్చగలదు.
- Community posts: `posts` resource ప్రస్తుతం ఎంపిక చేసిన projects కి pilot మాత్రమే, GA 2027 లో అని Google చెప్పింది.
- End screens, cards, monetization settings, Shorts audio library, comment pin: API లేదు (అంచనా, API reference ఆధారంగా).
- Comments: reply/moderation ఒక్కో action కి 50 units, అంటే రోజుకు గరిష్ఠంగా \~200 actions; A22 ను v1 లో read + draft-reply కి పరిమితం చేయాలి.

### Policy risks

- **Inauthentic content:** template తో తయారైనట్టు కనిపించే, mass-produced AI content కి monetization రాదు; health, legal, financial, political విషయాలపై "human expert" లా సలహా ఇచ్చే AI persona channels అనర్హం ([YPP policy](https://support.google.com/youtube/answer/1311392)). గమనిక: ఈ page ప్రకారం "inauthentic content" పేరు మార్పు 15 July 2025 న జరిగింది; shared facts లోని July 2026 తేదీని నేను ధృవీకరించలేకపోయాను. Doctors campaign లో నిజమైన doctor ముఖం, పేరు, review తప్పనిసరి.
- **Spam / channel networks:** ఒకే video ని అనేక tenant channels కి పంపకూడదు; A17 లో cross-tenant duplicate check ఉండాలి ([spam policy](https://support.google.com/youtube/answer/2801973)).
- **API data నియమాలు** ([Developer Policies](https://developers.google.com/youtube/terms/developer-policies)): authorized analytics ను consent ఉన్నంత కాలం దాచవచ్చు కానీ ప్రతి 30 రోజులకు authorization తిరిగి ధృవీకరించాలి; ఇతర API data 30 రోజుల్లో refresh లేదా delete; user అడిగితే లేదా disconnect చేస్తే 7 రోజుల్లో delete (Google settings లో revoke చేస్తే 30 రోజులు); వేర్వేరు owners channels data కలపకూడదు; API data నుంచి సొంత "score" లను YouTube metrics లా చూపకూడదు; user స్పష్టమైన consent లేకుండా uploads/comments automate చేయకూడదు.
- Competitor research (A03) కి public data మాత్రమే, 30 రోజుల పరిమితితో; `search.list` రోజుకు 100 calls మాత్రమే.

### A11, A12 implement చేయవలసినవి

**A11 Publishing**

- Per-channel encrypted refresh token, token health check, expiry కి ముందే reconnect alert.
- Resumable upload ను Temporal activity గా; session URI, `video_id` దాచి idempotent retry.
- `private + publishAt` scheduling; first publish ఎప్పుడూ manual approval.
- Upload తర్వాత క్రమం: processing poll → thumbnail → playlist → captions (long-form మాత్రమే).
- `containsSyntheticMedia`, `selfDeclaredMadeForKids` ను ప్రతి upload లో స్పష్టంగా set చేయడం.
- రెండు buckets కి quota ledger; quota అయిపోతే మరుసటి రోజుకు queue (reset: midnight Pacific Time).

**A12 Analytics**

- రోజువారీ Analytics API pull (T-3 రోజుల వరకు మాత్రమే నమ్మదగిన data); live counts కి `videos.list`.
- Reporting API job ఒకసారి సృష్టించి reach reports నుంచి impressions, CTR ingest చేయడం.
- Retention curve ను video కి ఒకసారి (day 7) తీసుకోవడం.
- 30-రోజుల re-verification, disconnect అయితే 7 రోజుల్లో deletion job.
- Dashboard లో YouTube metrics, మన సొంత లెక్కలను వేర్వేరుగా label చేయడం.

## 8. Instagram మరియు Facebook (Meta) integration

**V1 లో ఒకే Meta app, "Instagram API with Facebook Login" route వాడాలి; Business Verification + App Review (Advanced Access) launch కు critical path కాబట్టి మొదటి వారంలోనే మొదలుపెట్టాలి, 4–8 వారాలు buffer ఉంచాలి (అంచనా).**

### 8.1 రెండు routes — ఏది వాడాలి

| అంశం | Facebook Login for Business | Business Login for Instagram |
| --- | --- | --- |
| Host | `graph.facebook.com` | `graph.instagram.com` |
| Page linkage | IG professional account ఒక Facebook Page కు link అయి ఉండాలి | అవసరం లేదు |
| Token | Facebook User / Page token | Instagram User token |
| ప్రత్యేకం | collaborator tags, hashtag search, `story_insights` webhook, resumable upload | Page లేని IG-only accounts |

మూలం: [Instagram Platform overview](https://developers.facebook.com/docs/instagram-platform/overview), [webhooks](https://developers.facebook.com/docs/instagram-platform/webhooks).

- **నిర్ణయం:** Facebook Login route. ఒకే login తో FB Page + IG రెండూ connect అవుతాయి. [App Review doc](https://developers.facebook.com/docs/instagram-platform/app-review) ప్రకారం ఒక app రెండు logins ను కలిపి వాడకూడదు; Page లేని IG accounts కోసం తర్వాత రెండో app + `InstagramLoginAdapter`.
- Account తప్పనిసరిగా professional (Business/Creator) అయి ఉండాలి; personal accounts కు API publishing లేదు. Onboarding wizard లో ఈ check ఉండాలి.

### 8.2 Instagram publishing flow

1. `POST /{ig-id}/media` — container సృష్టి (`image_url` / `video_url`, `media_type=REELS` లేదా `STORIES`, `caption`, `is_ai_generated`).
2. Carousel: ప్రతి item కు `is_carousel_item=true` container, తర్వాత `media_type=CAROUSEL` + `children` (గరిష్ఠం 10).
3. `GET /{container-id}?fields=status_code` — `FINISHED` వచ్చే వరకు నిమిషానికి ఒకసారి, గరిష్ఠం 5 నిమిషాలు.
4. `POST /{ig-id}/media_publish` (`creation_id`).

- Limit: account కు rolling 24 గంటల్లో 100 API posts (carousel = 1); అదే doc లో carousel విభాగం 50 అని చెబుతోంది, కాబట్టి A11 ప్రతిసారి `GET /{ig-id}/content_publishing_limit` చదవాలి. Containers: 24 గంటల్లో 400; publish కాని container 24 గంటల్లో expire. ([Content publishing](https://developers.facebook.com/docs/instagram-platform/content-publishing), [IG User media reference](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media))
- Media public URL లో ఉండాలి: R2 signed URL కనీసం 24 గంటలు valid గా ఉంచాలి.
- IG API లో native scheduling parameter కనిపించలేదు; scheduling మొత్తం Temporal timer ద్వారా.

| రకం | Specs |
| --- | --- |
| Image | JPEG మాత్రమే, 8 MB, aspect 4:5 నుంచి 1.91:1, width 320–1440 px |
| Reel | MP4/MOV (moov atom ముందు), H.264/HEVC, AAC 48 kHz, 23–60 fps, 9:16 సిఫార్సు, 3 sec–15 min, 300 MB, 25 Mbps |
| Story video | 3–60 sec, 100 MB; image JPEG 8 MB |
| Reel cover | `cover_url` JPEG 8 MB, లేదా `thumb_offset` |

### 8.3 API చేయలేనివి

- Story stickers (link, poll, location) publish కావు; filters లేవు.
- Reels లో music tagging original audio కు మాత్రమే. June 2026 లో Instagram Audio API (`GET /ig_audio`) వచ్చింది, కానీ licensed music తో publish చేయవచ్చని doc లో స్పష్టత దొరకలేదు; V1 లో voiceover + licensed stock music ను video లోనే mix చేయాలి.
- Shopping tags కు Instagram Shop, `catalog_management`, `instagram_shopping_tag_products` కావాలి; V1 లో లేదు.
- `collaborators` (3 usernames వరకు) Facebook Login లో మాత్రమే; Stories కు లేదు.
- `alt_text` images కు మాత్రమే. Branded content: publishing guide "not supported" అంటోంది, [changelog](https://developers.facebook.com/docs/instagram-platform/changelog) April 2026 లో `is_paid_partnership` జోడించింది; వాడే ముందు test చేయాలి.

### 8.4 Permissions

| పని | Permissions |
| --- | --- |
| IG publish | `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement` |
| IG insights | `instagram_manage_insights` |
| IG comments / DMs (A22) | `instagram_manage_comments`, `instagram_manage_messages` |
| FB Page publish | `pages_manage_posts`, `pages_read_engagement`, videos కు `publish_video` |
| FB comments, insights | `pages_manage_engagement`, `pages_read_user_content`, `read_insights` |
| FB inbox | `pages_messaging`, `pages_manage_metadata` (webhook subscription) |

IG Login route లో పేర్లు: `instagram_business_basic`, `_content_publish`, `_manage_comments`, `_manage_messages`, `_manage_insights`. V1 లో publish + insights + comments మాత్రమే అడగాలి; వాడని permission అడగడం rejection కు సాధారణ కారణం ([Permissions reference](https://developers.facebook.com/docs/permissions)). Messaging permissions Phase 2.

### 8.5 App Review, Business Verification, Access

- Standard Access: app లో role ఉన్న users మాత్రమే; సొంత agency accounts కు ఇది సరిపోతుంది. ఇతర tenants కు Advanced Access = Business Verification + App Review.
- Submit చేసే ముందు ప్రతి permission తో కనీసం ఒక successful API call (30 రోజుల్లోపు) ఉండాలి ([submission guide](https://developers.facebook.com/documentation/resp-plat-initiatives/individual-processes/app-review/submission-guide)).
- Timeline: Meta FAQ verification "a few days" అంటుంది; 2026 developer forum reports లో verification [22+ business days](https://communityforums.atmeta.com/questions-and-discussions-26/business-verification-in-review-since-oct-1-2026-22-business-days-blocking-advanced-access-for-an-instagram-publishing-app-181550), review 10–20 రోజులు కనిపిస్తున్నాయి. Rejection + resubmit తో 4–8 వారాలు (అంచనా).

### 8.6 Tokens

| Token | Lifetime | చర్య |
| --- | --- | --- |
| Short-lived user | సుమారు 1 గంట | వెంటనే server లో exchange |
| Long-lived user | సుమారు 60 రోజులు | 45వ రోజు re-auth reminder |
| Long-lived Page | స్థిర expiry లేదు; password మార్పు, role తొలగింపు, app removal తో invalid | రోజూ health check |

మూలం: [Long-lived tokens](https://developers.facebook.com/docs/facebook-login/guides/access-tokens/get-long-lived). Tokens ను encrypt చేసి (KMS envelope) store చేయాలి; social passwords ఎప్పుడూ తీసుకోము.

### 8.7 Facebook Pages API

- Text/link: `POST /{page-id}/feed`; photo: `POST /{page-id}/photos` (`url`).
- Native scheduling: `published=false` + `scheduled_publish_time`, request సమయం నుంచి 10 నిమిషాలు–30 రోజుల మధ్య ([Pages API posts](https://developers.facebook.com/docs/pages-api/posts)).
- Reels: `POST /{page-id}/video_reels` `upload_phase=start` → `rupload.facebook.com` కు upload (`file_url` header) → `upload_phase=finish`, `video_state=PUBLISHED`. Specs: 9:16, 1080x1920 సిఫార్సు, 3–90 sec, 24–60 fps; limit 24 గంటల్లో 30 Reels ([Reels publishing](https://developers.facebook.com/docs/video-api/guides/reels-publishing)).
- Reels/videos కు native scheduling ను verify చేయలేకపోయాను; అందుకే FB లో కూడా Temporal timer default.

### 8.8 Insights, webhooks, A22

- IG media: `views`, `reach`, `likes`, `comments`, `saved`, `shares`, `reposts`, `total_interactions`; Reels కు `ig_reels_avg_watch_time`, `reels_skip_rate`. Data 48 గంటల వరకు ఆలస్యం; Story metrics 24 గంటలే; carousel లోని items కు insights లేవు ([Media insights](https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/insights/)).
- Deprecated: IG `plays`, `clips_replays_count`, `impressions` (April 2025 నుంచి `views`); FB `page_fans` (Nov 2025, బదులు `page_follows`); FB reach/impressions metrics (`page_impressions_unique`, `post_impressions_unique`, video impressions) v26.0 తో తొలగుతాయి, బదులు `page_media_view`, `post_media_view` ([v25 changelog](https://developers.facebook.com/docs/graph-api/changelog/version25.0)). A12 metric పేర్లను config table లో ఉంచాలి, code లో hardcode చేయకూడదు.
- Webhooks: `comments`, `mentions`, `story_insights`; app Live mode + Advanced Access కావాలి; IG account public అయి ఉండాలి. IG DMs Facebook Login route లో Messenger Platform webhooks ద్వారా వస్తాయి.
- A22: comment replies drafts గా; DM replies కు user మొదట message చేసి ఉండాలి, 24-hour window ఉంటుంది (ఈ window ను ఈ research లో మళ్లీ verify చేయలేదు). Sensitive విషయాలు ఎప్పుడూ human కు.

### 8.9 AI labelling

- IG: container లో `is_ai_generated=true` (June 2026 నుంచి) "AI info" label ను వేస్తుంది.
- 2 Dec 2026 నుంచి realistic AI images కు కూడా label తప్పనిసరి; label లేని realistic AI content recommendations కు అర్హత కోల్పోతుంది ([TechCrunch](https://techcrunch.com/2026/12/02/instagram-cracks-down-on-undisclosed-realistic-ai-generated-content/), [Meta help](https://www.meta.com/help/artificial-intelligence/1783222608822690/)).
- నియమం: avatar video, AI voice, photorealistic image ఉన్న ప్రతి asset కు A16 `ai_disclosure_required=true` set చేస్తుంది. FB Pages API లో సమానమైన parameter verify కాలేదు; అక్కడ caption disclosure + C2PA metadata వాడాలి.

### 8.10 Failure modes — A11 చర్యలు

| Failure | A11 చర్య |
| --- | --- |
| Container `ERROR` | FFmpeg తో spec ప్రకారం re-encode, ఒక్క retry; తర్వాత A17 కు |
| `IN_PROGRESS` 5 నిమిషాలు దాటితే | backoff తో 30 నిమిషాల వరకు; తర్వాత కొత్త container |
| `EXPIRED` | కొత్త container |
| Token invalid (error 190) | account `needs_reauth`, ఆ account jobs pause, user కు alert; retry loop వద్దు |
| Permission కోల్పోవడం (error 10/200) | publish ఆపి reconnect wizard |
| Rate limit (4/17/32, publishing limit) | queue లో తర్వాతి slot కు మార్చడం |
| Page Publishing Authorization / 2FA | user కు సూచనలు; auto-retry లేదు |
| Duplicate ప్రమాదం | Temporal idempotency key; retry ముందు `GET /{ig-id}/media` తో check |

Error codes Meta సాధారణ Graph API codes; implementation సమయంలో error reference తో సరిచూడాలి.

### 8.11 Launch ముందు Meta కు submit చేయాల్సినవి

- [ ] Teamlink పేరుతో Meta Business portfolio; Business Verification documents (Certificate of Incorporation, GST, website domain verification)
- [ ] Business-type Meta app, Facebook Login for Business configuration
- [ ] Public Privacy Policy URL, Terms URL, Data Deletion callback/instructions URL, app icon
- [ ] ప్రతి permission కు use-case వివరణ + end-to-end screencast (login → account ఎంపిక → preview → publish → live post)
- [ ] ప్రతి permission తో test API call (30 రోజుల్లోపు)
- [ ] Reviewer కోసం test login credentials + test Page/IG account
- [ ] Webhook endpoint (valid TLS), verify token
- [ ] App ను Live mode కు మార్చడం; Data Use Checkup / annual Data Access Renewal calendar reminder

## 9. Future platforms మరియు integration adapter

**YouTube, Instagram, Facebook లను మన సొంత direct integration తో నిర్మించాలి; తర్వాతి platforms ను Google Business Profile → LinkedIn → Threads → X → Pinterest క్రమంలో, అన్నింటినీ ఒకే `SocialPlatformAdapter` interface వెనుక చేర్చాలి. API చేయలేని పనిని UI లో స్పష్టంగా "Manual posting అవసరం" అని చూపాలి.**

### 9.1 Platform వారీ official API స్థితి (Dec 2026)

| Priority | Platform | Text / Image / Video | Access, approval | ఖర్చు | ముఖ్య limits | Analytics | Indian SMB కి కారణం |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Google Business Profile | Text + photo: అవును. Video in post: docs లో నిర్ధారణ లేదు, కాబట్టి manual. Product posts API లో లేవు | Google Cloud project కు "Basic API Access" form; quota 0 QPM అంటే ఇంకా approve కాలేదు, 300 QPM అంటే approved ([prereqs](https://developers.google.com/my-business/content/prereqs)); review సుమారు 14 రోజుల్లో ([FAQ](https://developers.google.com/my-business/content/faq)) | ఉచితం | 300 QPM; ఒక profile కు 10 edits/min ([limits](https://developers.google.com/my-business/content/limits)) | Performance API: views, calls, direction requests (location స్థాయి) | డాక్టర్, clinic, coaching centre లకు "near me" search నుంచే customers వస్తారు |
| 2 | LinkedIn | Text, image, video: అవును (Company Page కు `w_organization_social`, వ్యక్తిగత profile కు `w_member_social`) | Community Management API: ముందు Development tier, తర్వాత screen recording తో Standard tier ([app review](https://learn.microsoft.com/en-us/linkedin/marketing/community-management-app-review)). Reject అయితే అదే app తో మళ్లీ apply చేయలేరు | ఉచితం | Development tier: app కు 500 calls/24h, member కు 100 calls/24h, గరిష్ఠం 12 నెలలు ([migration guide](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/community-management-api-migration-guide)) | Page, post, follower statistics | B2B services, recruitment, coaching; Teamlink సొంత agency కి నేరుగా ఉపయోగం |
| 3 | Threads | Text, image, video, carousel (20 items వరకు): అవును ([posts](https://developers.facebook.com/documentation/threads/posts)) | Meta App Review: `threads_basic`, `threads_content_publish` | ఉచితం | 250 posts/24h, 1,000 replies/24h per profile ([overview](https://developers.facebook.com/documentation/threads/overview)) | Post, account insights | Instagram content ను తక్కువ అదనపు శ్రమతో తిరిగి వాడవచ్చు |
| 4 | X | Text, image, video: అవును | Developer Console లో credits కొనాలి; subscription tiers ఇక లేవు | Post కు $0.015 (Rs1.35); link ఉన్న post కు $0.20 (Rs18); own data read $0.001 ([pricing](https://docs.x.com/x-api/getting-started/pricing)) | నెలకు 3 million post reads cap; posting rate limit pricing page లో లేదు | Paid reads ద్వారా | Local SMB audience తక్కువ; ప్రతి call కు డబ్బు, కాబట్టి A23 budget cap తప్పనిసరి |
| 5 | Pinterest | Image pin, video pin: అవును. Text-only: లేదు | Business account; Trial access లో pins సృష్టించినవారికే కనిపిస్తాయి; demo video తో Standard access ([access tiers](https://developers.pinterest.com/docs/key-concepts/access-tiers/)) | ఉచితం | Trial: 1,000 requests/day; Standard: 100 requests/sec per user ([rate limits](https://developers.pinterest.com/docs/reference/rate-limits.md)) | Pin analytics | Fashion, jewellery, interiors, food వంటి visual వ్యాపారాలకు మాత్రమే |

గమనిక: LinkedIn Development tier కు 12 నెలల గడువు ఉన్నందున, integration నిర్మాణం మొదలుపెట్టే సమయానికే apply చేయాలి. GBP access form ను మాత్రం ముందుగానే పంపవచ్చు.

### 9.2 SocialPlatformAdapter interface

```python
from typing import Protocol

class SocialPlatformAdapter(Protocol):
    platform: str  # "youtube", "instagram", "linkedin", ...

    def connect(self, tenant_id: str, auth_code: str, redirect_uri: str) -> "ConnectedAccount": ...
    def refresh_token(self, account_id: str) -> "TokenStatus": ...
    def validate_permissions(self, account_id: str) -> list["MissingScope"]: ...
    def capabilities(self, account_id: str | None = None) -> "CapabilitySet": ...
    def validate_content(self, account_id: str, post: "PostDraft") -> list["ValidationIssue"]: ...
    def publish(self, account_id: str, post: "PostDraft", idempotency_key: str) -> "PublishResult": ...
    def schedule(self, account_id: str, post: "PostDraft", publish_at: "datetime") -> "PublishResult": ...
    def get_publish_status(self, account_id: str, publish_id: str) -> "PublishStatus": ...
    def fetch_metrics(self, account_id: str, post_ids: list[str], since: "datetime") -> list["MetricRow"]: ...
    def fetch_comments(self, account_id: str, post_id: str, cursor: str | None) -> "CommentPage": ...
    def revoke(self, account_id: str) -> None: ...
```

నియమాలు:

- `connect` లో OAuth మాత్రమే; password ఎప్పుడూ అడగము. Tokens encrypt చేసి నిల్వ చేస్తాము; app keys environment/secret manager నుంచి వస్తాయి.
- Platform కు native scheduling లేకపోతే `schedule` ను Temporal timer + `publish` గా అమలు చేస్తాము; A11 కు తేడా కనిపించదు.
- `publish` ఎప్పుడూ `idempotency_key` తీసుకుంటుంది, కాబట్టి Temporal retry లో ఒకే post రెండుసార్లు వెళ్లదు.
- `PublishResult.status` విలువలు: `published`, `processing`, `failed`, `manual_required`.

### 9.3 Capabilities matrix

ప్రతి adapter ఒక `CapabilitySet` ఇస్తుంది. A10 Platform Optimization దీన్ని చూసి format, పొడవు, aspect ratio నిర్ణయిస్తుంది; A11 Publishing & Scheduling దీన్ని చూసి API route లేదా manual route ఎంచుకుంటుంది. ప్రతి action కు మూడు విలువల్లో ఒకటి: `api`, `manual`, `unsupported`.

```json
{
  "platform": "google_business_profile",
  "verified_on": "2026-12-10",
  "actions": {
    "post_text": "api",
    "post_image": "api",
    "post_video": "manual",
    "product_post": "manual",
    "native_schedule": "unsupported",
    "fetch_metrics": "api",
    "fetch_comments": "api"
  },
  "limits": {"edits_per_min": 10, "requests_per_min": 300},
  "cost_per_post_usd": 0
}
```

- ఇది code లో కాకుండా `platform_capabilities` table లో ఉంటుంది; ప్రతి row కు `verified_on` మరియు `source_url` ఉంటాయి, ఎందుకంటే platform policies తరచుగా మారతాయి.
- `manual` అయితే UI లో పసుపు రంగు badge "Manual posting అవసరం" కనిపిస్తుంది. User కు final file download, caption copy button, దశల వారీ సూచనలు ఇస్తాము; post చేసిన తర్వాత user URL paste చేసి "Posted" గా గుర్తిస్తాడు, అప్పుడు A12 Analytics ఆ post ను track చేస్తుంది.
- `unsupported` అయితే calendar లో ఆ option నే చూపము. API లేని పనిని browser automation తో చేయము.

ఉదాహరణ: "డాక్టర్ల కోసం 30 రోజుల campaign" లో Day 5 Reel ను GBP కు కూడా పంపమంటే, A11 image + text post ను API ద్వారా పంపి, video కు manual task సృష్టిస్తుంది.

### 9.4 Direct integration vs aggregator

| అంశం | Direct (మన సొంత adapters) | Aggregator (ఉదా. Ayrshare) |
| --- | --- | --- |
| ఖర్చు | API ఉచితం (X మినహా); శ్రమ engineering మరియు app review లో | Premium $149/నెల (1 profile), Launch $299/నెల (10 profiles), Business $599/నెల (30 profiles), తర్వాత ఒక్కో profile కు సుమారు $8.99 ([pricing](https://www.ayrshare.com/pricing/), [ధరల పోలిక](https://info.bundle.social/comparison/ayrshare)) |
| ఒక client కు | సుమారు Rs0 | 30 profiles వద్ద సుమారు $20 = Rs1,800/నెల |
| Approval | ప్రతి platform కు మనమే review దాటాలి | Aggregator యొక్క approved app వాడతాము; review అవసరం లేదు |
| Tokens, data | మన database లోనే | మూడో సంస్థ దగ్గర; DPDP కింద అదనపు data processor |
| నియంత్రణ | `containsSyntheticMedia` వంటి కొత్త fields వెంటనే వాడవచ్చు | Aggregator support ఇచ్చే వరకు ఆగాలి |

సిఫార్సు:

- **ఇప్పుడు (YouTube, Instagram, Facebook):** direct. ఈ మూడే product కు ప్రాణం; Indian SMB ధరల్లో ఒక client కు నెలకు Rs1,800 aggregator fee margin ను తినేస్తుంది (అంచనా), AI-label మరియు quota నియంత్రణ మన చేతిలో ఉండాలి.
- **తర్వాత:** GBP మరియు Threads direct (ఉచితం, సరళమైన API). LinkedIn direct, కానీ approval reject అయితే లేదా ఆలస్యమైతే `AggregatorAdapter` ను అదే interface వెనుక తాత్కాలిక fallback గా పెట్టవచ్చు. X మరియు Pinterest ను customers అడిగినప్పుడే చేర్చాలి.
- Aggregator వాడినా అది కూడా ఒక `SocialPlatformAdapter` మాత్రమే; A10, A11 లేదా UI లో ఏ మార్పూ అవసరం ఉండదు.

## 10. AI provider layer – models, ధరలు, adapter design

**ప్రతి capability కి ఒక default, ఒక fallback provider ఉండాలి; అవన్నీ ఒకే adapter interface వెనుక ఉంటాయి, కాబట్టి provider ని మార్చడానికి `api_providers` table లో configuration మార్పు చాలు, code rewrite అవసరం లేదు.**

ధరలు 10 Dec 2026 న చూసినవి; Rs90 = $1. Launch ముందు ప్రతి ధరను మళ్లీ సరిచూడాలి.

### 10.1 LLMs (per 1M tokens, input / output)

| Provider / model | ధర | Telugu/Hindi | API, commercial use |
| --- | --- | --- | --- |
| Anthropic Claude Sonnet 5.5 | $2 / $10 ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)) | చాలా బాగుంది | అవును; Batch API తో 50% తగ్గింపు |
| Anthropic Claude Haiku 5.5 | $0.10 / $0.50 (prompt 100K tokens లోపు; పైన $0.50 / $2.50) | బాగుంది | అవును |
| Google `gemini-3.5-flash` | $1.50 / $9 ([pricing](https://ai.google.dev/gemini-api/docs/pricing)) | బాగుంది | అవును; paid tier data training కి వాడరు |
| Google `gemini-3.1-flash-lite` | $0.25 / $1.50 | సరిపోతుంది | అవును |
| OpenAI `gpt-6.2-sol` | సుమారు $1 / $5; [pricing page](https://developers.openai.com/api/docs/pricing) లో tier బట్టి రెట్టింపు rows ఉన్నాయి, నిర్ధారించలేదు | బాగుంది | అవును |
| Sarvam-105B (low-cost, Indic) | Rs10 / Rs25, introductory, 2026 చివరి వరకు ([pricing](https://docs.sarvam.ai/api/getting-started/pricing)) | Indian languages కోసం తయారైంది | అవును; GST అదనం |

- **Default:** Claude Sonnet 5.5 (strategy, scripts, A14–A17 checks). **Fallback:** `gemini-3.5-flash`.
- Classification, tagging, hashtags వంటి చిన్న పనులకు Haiku 5.5.

### 10.2 Image generation

| Provider / model | ధర | Telugu text | API, commercial use |
| --- | --- | --- | --- |
| OpenAI `gpt-image-2.6` | token-based; per-image ధర page లో లేదు, సుమారు $0.03–0.04 (అంచనా) | AI-rendered Telugu నమ్మదగదు | అవును |
| Google `gemini-3.1-flash-image` | 1K image కి సుమారు $0.067; Imagen 4 $0.04 ([pricing](https://ai.google.dev/gemini-api/docs/pricing)) | నమ్మదగదు | అవును; SynthID watermark |
| FLUX.2 \[pro\] | సుమారు $0.03 per megapixel ([BFL docs](https://docs.bfl.ai/quick_start/pricing); ధర cells చదవలేకపోయాను, [secondary source](https://perkstack.co/blog/cheapest-flux-2-pro-api)) | నమ్మదగదు | అవును; **FLUX.2 \[dev\] weights non-commercial** |
| Recraft V4 / V4.1 | $0.04 / $0.035 per image ([pricing](https://www.recraft.ai/docs/api-reference/pricing.md)) | నమ్మదగదు | API paid units; Free plan images Recraft సొంతం |
| Ideogram 4.0 | $0.03 Turbo, $0.06 Default, $0.10 Quality ([pricing](https://ideogram.ai/features/api-pricing)) | English text బాగుంది | అవును |

- **Default:** FLUX.2 \[pro\] (background, photo). **Fallback:** Imagen 4. Vector/logo కి Recraft.
- Telugu/Hindi text ఎప్పుడూ A08/A20 లో Noto Sans Telugu తో composite చేయాలి.
- Midjourney కి official API లేదు: వాడకూడదు.

### 10.3 Video generation (per second)

| Provider / model | ధర | API, commercial use |
| --- | --- | --- |
| Google Veo 3.1 Lite | $0.05 (720p), $0.08 (1080p); Fast $0.10–0.12; Standard $0.40 ([pricing](https://ai.google.dev/gemini-api/docs/pricing)) | అవును; ఇంకా `-preview` model |
| Kling 3.0 | $0.084 (720p), $0.112 (1080p), audio లేకుండా ([Kling docs](https://kling.ai/document-api/pricing/base/video.md)) | అవును; prepaid unit packs, validity తో |
| Runway `gen4_turbo` / `gen4.5` | $0.05 / $0.12 ([pricing](https://docs.dev.runwayml.com/guides/pricing/)) | అవును; 1 credit = $0.01 |
| Luma Ray 3.2 | 5s 720p clip $0.30, 1080p $1.20 ([secondary source](https://aireiter.com/blog/video-generation-api-pricing-billing-dimensions)) | అవును; legacy Dream Machine API 24 Oct 2026 న తొలగించారు |
| Wan 2.2 self-hosted (Apache 2.0) | RTX 4090 సుమారు $0.36/hr, 5s 720p clip కి సుమారు $0.05 (5B model); 14B model కి 80GB GPU, clip కి $0.34–0.50 ([source 1](https://www.ssdnodes.com/learn/lang/pcm/self-hosted-ai-video-generator), [source 2](https://www.spheron.network/blog/deploy-wan-2-7-gpu-cloud-ai-video-generation/)) | సొంత GPU ops అవసరం; Wan 2.5+ కి open weights లేవు |

- **Default:** Veo 3.1 Lite (B-roll). **Fallback:** Runway `gen4_turbo`.
- Self-hosted Wan నెలకు వేల clips దాటినప్పుడే (అంచనా); Phase 1 లో వద్దు.
- ఎక్కువ videos FFmpeg/Remotion templates + stock + images తో తయారవ్వాలి; generative video కొన్ని seconds కి మాత్రమే.

### 10.4 Talking avatars

| Provider | ధర | గమనిక |
| --- | --- | --- |
| Hedra Character-3 | $0.025/s (540p), $0.05/s (720p), $0.0625/s (1080p) ([model page](https://www.hedra.com/models/video/hedra/character-3)) | Audio-driven: Sarvam Telugu audio ఇస్తే lip-sync; prepaid wallet |
| HeyGen Avatar IV | Photo Avatar నిమిషానికి $2.31–3.00, Digital Twin $4–4.83 ([HeyGen help](https://help.heygen.com/en/articles/10060327-heygen-api-pricing-credits-explained); రెండు pages లో వేర్వేరు ధరలు) | API wallet మాత్రమే; Creator/Pro subscription resale కి కాదు |

- **Default:** Hedra Character-3. **Fallback:** HeyGen Avatar IV.
- నిజమైన వ్యక్తి ముఖం/voice కి `consent_records` లేకుండా request నే పంపకూడదు.

### 10.5 Text-to-speech

| Provider / model | ధర | 10,000 chars కి | Telugu/Hindi |
| --- | --- | --- | --- |
| Sarvam Bulbul v3 | Rs3 per 1,000 chars; v4 Flash Rs2 ([pricing](https://docs.sarvam.ai/api/getting-started/pricing)) | Rs30 / Rs20 | ఉత్తమం; code-mixed Telugu-English |
| ElevenLabs v3/v4 | $0.08 per 1,000; Flash $0.04 ([pricing](https://elevenlabs.io/pricing/api)) | Rs72 / Rs36 | Telugu ఉంది; accent పరీక్షించాలి |
| Google Chirp 3: HD | $30 per 1M chars, నెలకు 1M free ([pricing](https://cloud.google.com/text-to-speech/pricing)) | Rs27 | `te-IN`, `hi-IN` ఉన్నాయి |
| OpenAI `tts-1`, `gpt-4o-mini-tts` | 6 Jan 2027 న API నుండి తొలగిస్తున్నారు ([report](https://mixed-news.com/en/openai-tts-replacement-gpt-realtime-2-1-mini-audio-speech-not-supported/)) | – | **వాడకూడదు** |

- **Default:** Sarvam Bulbul v3. **Fallback:** Google Chirp 3: HD. English premium voice కి ElevenLabs.

### 10.6 Speech-to-text (subtitles)

| Provider / model | ధర | Telugu |
| --- | --- | --- |
| Sarvam Saaras (Speech to Text) | Rs0.49/min, diarization తో Rs0.59 ([pricing](https://docs.sarvam.ai/api/getting-started/pricing)) | ఉత్తమం |
| Deepgram Nova-3 | pre-recorded సుమారు $0.0043/min, అంటే Rs0.39 ([pricing](https://deepgram.com/pricing)) | Telugu model July 2026 లో వచ్చింది ([changelog](https://developers.deepgram.com/changelog/2026/7/21)); పరీక్షించాలి |
| OpenAI `whisper-1` | 26 Feb 2027 న shutdown; replacement `gpt-transcribe` ([deprecations](https://developers.openai.com/api/docs/deprecations.md)) | బలహీనం |
| ElevenLabs Scribe v3 | $0.20/hour ([pricing](https://elevenlabs.io/pricing/api)) | పరీక్షించలేదు |

- **Default:** Sarvam Saaras. **Fallback:** Deepgram Nova-3.
- మన సొంత script నుండి వచ్చిన voiceover కి STT అవసరం లేదు; script text ని forced alignment తో subtitle చేయాలి.

### 10.7 Adapter architecture

```python
class ProviderResult(BaseModel):
    output_uri: str | None      # R2 object key
    text: str | None
    units: dict                 # {"input_tokens": 1200, "seconds": 8}
    cost_usd: Decimal
    provider: str
    model: str

class LLMProvider(Protocol):
    async def complete(self, req: LLMRequest) -> ProviderResult: ...
class ImageProvider(Protocol):
    async def generate(self, req: ImageRequest) -> ProviderResult: ...
class VideoProvider(Protocol):
    async def submit(self, req: VideoRequest) -> str: ...        # job id
    async def poll(self, job_id: str) -> ProviderResult: ...
class TTSProvider(Protocol):
    async def synthesize(self, req: TTSRequest) -> ProviderResult: ...
class STTProvider(Protocol):
    async def transcribe(self, req: STTRequest) -> ProviderResult: ...
class AvatarProvider(Protocol):
    async def submit(self, req: AvatarRequest) -> str: ...
    async def poll(self, job_id: str) -> ProviderResult: ...
```

Agents ఎప్పుడూ vendor SDK ని నేరుగా పిలవవు; `router.get("tts", language="te", tier="standard")` అని అడుగుతాయి.

```sql
CREATE TABLE api_providers (
  id uuid PRIMARY KEY,
  capability text NOT NULL,        -- llm | image | video | tts | stt | avatar
  provider text NOT NULL,          -- 'sarvam'
  model text NOT NULL,             -- 'bulbul:v3'
  adapter_class text NOT NULL,     -- 'adapters.tts.SarvamTTS'
  languages text[],                -- {te,hi,en}
  price jsonb NOT NULL,            -- {"unit":"1k_chars","amount":3,"currency":"INR"}
  priority int NOT NULL,           -- 1 = default, 2 = fallback
  secret_ref text NOT NULL,        -- secrets manager path, key కాదు
  allow_byok boolean DEFAULT false,
  commercial_notes text,
  status text DEFAULT 'active',    -- active | degraded | disabled
  price_checked_at date
);
```

- **Routing rules:** capability → language → quality tier → tenant budget → `priority`. ఉదాహరణ: `tts` + `te` → Sarvam; `tts` + `en` + premium → ElevenLabs. Sensitive topics కి ఎప్పుడూ Sonnet 5.5, చౌక model కాదు.
- **Failover:** timeout లేదా 5xx వస్తే backoff తో 2 retries, తర్వాత తదుపరి `priority` provider. 4xx content-policy refusal కి failover వద్దు; A16 Compliance & Policy కి పంపాలి.
- **Circuit breaker:** Redis లో provider వారీ counter; 60 seconds లో 5 failures వస్తే 5 నిమిషాలు `degraded`, తర్వాత ఒక test call (సంఖ్యలు అంచనా, config లో మార్చవచ్చు).
- **Cost metering:** ప్రతి call తర్వాత `usage_events` row (tenant, campaign, agent, provider, units, cost\_usd) వెళ్తుంది; A23 Cost & Budget Controller budget దాటితే workflow ని pause చేసి చౌక tier కి మారుస్తుంది. Video/avatar jobs కి ముందుగా estimate reserve చేయాలి.
- **Secrets:** keys secrets manager లో (Doppler, AWS Secrets Manager లేదా Vault); DB లో `secret_ref` మాత్రమే; code, repo, logs లో key ఉండకూడదు.
- **BYOK:** `tenant_provider_keys` (tenant\_id, provider, secret\_ref) ఉంటే ఆ tenant calls వారి key తో వెళ్తాయి; cost metering కొనసాగుతుంది కానీ మన bill లో చేరదు.
- **Swap rule:** కొత్త model = కొత్త row; కొత్త vendor = ఒక adapter class + row. Agents, workflows మారవు.

### 10.8 జాగ్రత్తగా చూడాల్సిన providers

- **Consumer subscriptions** (HeyGen Creator, Runway app, Kling app, ElevenLabs web plans): SaaS లో ఇతరుల కోసం generate చేయడానికి API plan నే వాడాలి; ప్రతి vendor ToS లో resale clause ని launch ముందు చదవాలి (నేను నిర్ధారించలేదు).
- **FLUX.2 \[dev\], Ideogram open weights:** self-host commercial use కి paid licence అవసరం.
- **Kling (Kuaishou, China):** client data residency, prepaid units expiry; default గా వద్దు.
- **OpenAI audio models:** 2027 ఆరంభంలో retire అవుతున్నాయి; వాటిపై ఏదీ కట్టకూడదు.
- **Voice cloning (ElevenLabs, HeyGen Digital Twin):** consent record ఉంటేనే adapter request ని అంగీకరిస్తుంది.
- **Preview models (Veo 3.1 `-preview`, Gemini TTS preview):** ధర, limits ముందస్తు notice తక్కువతో మారవచ్చు; fallback తప్పనిసరి.

## 11. Video production pipeline

**A06 Video Production ఒక scene-level pipeline: ప్రతి scene కి విడిగా visual source ఎంచుకుని, self-hosted workers మీద Remotion + FFmpeg తో assemble చేస్తాం; 45-second Reel ఖర్చు సుమారు Rs35–176, 8-minute video Rs164–1,001 (అంచనా).**

### 11.1 Pipeline దశలు

| # | దశ | ఏం జరుగుతుంది | Agent |
| --- | --- | --- | --- |
| 1 | Scene plan | A05 script ని 2–8 second scenes గా విడగొట్టి JSON తయారు చేస్తుంది | A06 |
| 2 | Visual sourcing | rules + budget ప్రకారం ప్రతి scene కి source ఎంపిక | A06, A08, A23 |
| 3 | Voiceover | Sarvam Bulbul v3 audio, scene వారీగా | A07 |
| 4 | Forced alignment | script text + audio నుంచి ప్రతి పదానికి start/end time (ms) | A07 |
| 5 | Assembly | clips, audio, music ducking, transitions | A06 |
| 6 | Subtitles | word timings తో synced captions | A06, A19 |
| 7 | Branding | intro/outro, logo, lower thirds, CTA end card (brand kit నుంచి) | A14 |
| 8 | Export | 9:16, 16:9, 1:1, 4:5 + safe zones | A10 |
| 9 | Automated QC | 11.5 లోని checks; fail అయితే ఆ scene మాత్రమే మళ్లీ తయారు | A17 |

Telugu forced alignment కి Sarvam Saaras timestamps లేదా open-source aligner వాడాలి; రెండింటినీ pilot లో పరీక్షించాలి (Whisper-large-v3 Telugu లో బలహీనం).

### 11.2 Scene plan ఉదాహరణ

```json
{
  "video_id": "vid_0142",
  "preset": "reel_educational",
  "language": "te",
  "scenes": [
    {
      "id": "s1", "duration_sec": 3.0,
      "narration": "మీ clinic Google లో కనిపిస్తోందా?",
      "visual_type": "avatar",
      "on_screen_text": "Google లో మీ clinic?",
      "transition_out": "whip_pan"
    },
    {
      "id": "s2", "duration_sec": 4.5,
      "narration": "Hyderabad లో చాలా మంది patients ముందు online లో వెతుకుతారు.",
      "visual_type": "stock_video",
      "stock_query": "patient searching phone clinic",
      "on_screen_text": "Patients ముందు online లో వెతుకుతారు",
      "transition_out": "cut"
    },
    {
      "id": "s3", "duration_sec": 4.0,
      "narration": "Google Business Profile పూర్తి చేస్తే calls పెరిగే అవకాశం ఉంది.",
      "visual_type": "motion_graphics",
      "template": "checklist_3_steps",
      "on_screen_text": "Profile • Photos • Reviews",
      "transition_out": "slide_up"
    }
  ]
}
```

### 11.3 Scene కి visual source ఎంపిక

| `visual_type` | ఎప్పుడు | Unit cost |
| --- | --- | --- |
| `stock_video` | సాధారణ b-roll (clinic, city, people) | Rs0 |
| `ai_image_motion` | stock దొరకని concept; parallax/zoom + animated overlay | $0.03–0.04 per image |
| `avatar` | hook, వివరణ, CTA (consent ఉన్న face/voice మాత్రమే) | సుమారు $0.05/sec |
| `ai_video` | premium tier లో "hero" shots మాత్రమే | సుమారు $0.03–0.08/sec |
| `motion_graphics`, `screen_capture` | numbers, steps, product demo | Rs0 (Remotion components) |

- Rule క్రమం: A23 budget → tier → stock relevance score threshold దాటితే stock → లేకపోతే AI image → `hero: true` మరియు premium అయితేనే AI video.
- Stock limits: Pexels default గా [200 requests/hour, 20,000/month](https://help.pexels.com/hc/en-us/articles/900005852323); Pixabay [100 requests/60 seconds, 24 గంటల cache తప్పనిసరి](https://pixabay.com/api/docs/). అందుకే search results cache చేసి, ఎంచుకున్న clips ని R2 లోకి download చేసి licence metadata తో దాచాలి.
- ప్రతి source ఒక adapter వెనుక ఉంటుంది: `StockProvider`, `ImageGenProvider`, `VideoGenProvider`, `AvatarProvider`, `RenderProvider`.
- Telugu on-screen text, captions ఎప్పుడూ real font (Noto Sans Telugu) తో composite అవుతాయి; AI image/video లోపల text render చేయించం.

### 11.4 Assembly options

| Option | ధర (Dec 2026) | Telugu shaping | బలం | బలహీనత |
| --- | --- | --- | --- | --- |
| Remotion (self-hosted) | 3 మంది వరకు ఉన్న company కి free; ఆపైన Automators [$0.01/render, minimum $100/month](https://www.remotion.dev/docs/license/pricing) + మన compute | Chromium లో render, HarfBuzz built-in | React components గా templates, animated captions, పూర్తి నియంత్రణ | workers మనమే నడపాలి |
| Raw FFmpeg | Free + compute | libass కి HarfBuzz build కావాలి | వేగం, concat/transcode కి ఉత్తమం | filter graphs నిర్వహణ కష్టం, animation పరిమితం |
| Shotstack | [Pay-as-you-go $0.20/minute; $39/month కి 250 minutes; $199 కి 2,000 minutes](https://www.shotstack.io/pricing) | పరీక్షించలేదు | infra అవసరం లేదు | provider మీద ఆధారం |
| Creatomate | [Essential $45/month (yearly billing), 2,000 credits; 30-second 720p video = 6.91 credits](https://creatomate.com/pricing) | పరీక్షించలేదు | template editor | 1080p కి credits ఎక్కువ; official rate page లో లేదు |

**సిఫార్సు:** Remotion తో composition, FFmpeg తో encode/loudness/concat. Remotion 5.0 లో founders, contractors కూడా headcount లో లెక్క ([మూలం](https://www.remotion.dev/docs/license/5-0-changes)), కాబట్టి Teamlink కి Company License ($100 = Rs9,000/month, 10,000 renders కలిపి) budget లో పెట్టాలి. Shotstack ని `RenderProvider` fallback గా ఉంచాలి.

### 11.5 "Professional video" కొలమానాలు (QC gate)

| Check | Pass విలువ | సాధనం |
| --- | --- | --- |
| Scene మార్పు | short-form లో సగటున ≤ 4 sec; long-form లో ≤ 8 sec | scene plan + `scdet` |
| Motion | 100% scenes లో కదలిక; freeze > 1.5 sec ఉండకూడదు | `freezedetect` |
| Visual వైవిధ్యం | కనీసం 3 రకాల `visual_type`; ఒకే రకం వరుసగా 3 scenes మించకూడదు | plan validator |
| Caption sync | పదం timing తేడా ≤ 100 ms; ఒక్కసారి 2 lines మించకూడదు | alignment data |
| Audio | −14 LUFS integrated, true peak ≤ −1 dBTP; voice ఉన్నప్పుడు music 18 dB తక్కువ | `loudnorm`, `ebur128` |
| Hook | మొదటి 2 seconds లో visual + text | plan validator |
| Technical | 1080p, 30 fps, black frames/silence > 1 sec లేవు | `blackdetect`, `silencedetect` |
| Safe zone | 9:16 లో పైన 14%, కింద 35%, పక్కల 6% లో text/logo లేదు (అంచనా, config) | layout check |
| Telugu | font glyph లోపాలు లేవు; frame screenshot ని A17 vision check | Remotion still |

పై పరిమితులు మన product ప్రమాణాలు (అంచనా); ఇవి దాటని output "slideshow" గా reject అవుతుంది. ఇది నాణ్యత gate మాత్రమే, views కి హామీ కాదు.

### 11.6 Format presets

| Preset | Aspect | Duration | సాధారణ scene mix |
| --- | --- | --- | --- |
| YouTube Shorts / Instagram Reels | 9:16 | 20–60 sec | avatar hook + stock + motion graphics |
| YouTube long-form | 16:9 | 6–10 min | avatar segments + stock + graphics chapters |
| Facebook video | 4:5 లేదా 1:1 | 30–120 sec | stock + large captions |
| Promotional | 9:16, 1:1 | 15–45 sec | AI video hero + offer card + CTA |
| Educational | 9:16, 16:9 | 1–8 min | graphics, steps, avatar |
| Explainer | 16:9 | 60–180 sec | motion graphics + screen capture |
| Product | 1:1, 9:16 | 20–60 sec | నిజమైన product photos/footage + AI image motion |
| Testimonial | 9:16, 1:1 | 30–90 sec | customer ఇచ్చిన నిజమైన footage + lower third |

Testimonial preset కి customer upload చేసిన నిజమైన footage మరియు consent record తప్పనిసరి. అది లేకపోతే "Illustrative example" label తో మాత్రమే తయారవుతుంది; avatar తో కల్పిత testimonial ఎప్పుడూ తయారు చేయం.

### 11.7 Render infrastructure, సమయం (అంచనా)

- Docker render worker: 8 vCPU / 16 GB, Chromium + FFmpeg + Noto fonts; Temporal లో ప్రతి scene ఒక activity (retry, R2 లో hash ఆధారిత cache).
- 45-second 1080p render: aspect కి 1–2 min; 4 aspects కలిపి సుమారు 6 min. AI generation తో end-to-end 5–10 min.
- 8-minute 16:9 render: 12–20 min; end-to-end 30–45 min. Volume పెరిగితే workers సంఖ్య పెంచడం లేదా Remotion Lambda.

### 11.8 ఖర్చు (అంచనా; Rs90 = $1)

| అంశం | 45-sec Reel (12 scenes) | 8-min video (80 scenes) |
| --- | --- | --- |
| Scene plan LLM (Sonnet 5.5) | 20k in + 5k out = $0.09 = Rs8 | 60k in + 15k out = $0.27 = Rs24 |
| Voiceover (Bulbul v3) | 750 chars × Rs30/10,000 = Rs2.3 | 7,500 chars = Rs22.5 |
| AI images | 5 × $0.04 = Rs18 | 30 × $0.04 = Rs108 |
| Render compute ($0.40/hour) | 6 min = Rs3.6 | 15 min = Rs9 |
| Remotion renders | 4 × $0.01 = Rs3.6 | 1 × $0.01 = Rs0.9 |
| **Economy మొత్తం** | **Rs35** | **Rs164** |
| + Avatar ($0.05/sec) | 12 sec = Rs54 → **Standard Rs89** | 90 sec = Rs405 → **Standard Rs569** |
| + AI video ($0.08/sec) | 12 sec = Rs86 → **Premium Rs176** | 60 sec = Rs432 → **Premium Rs1,001** |

Stock footage Rs0. Remotion minimum $100/month స్థిర ఖర్చు పై లెక్కలో లేదు; QC fail అయిన scenes మళ్లీ తయారు చేయడానికి 15–20% అదనం ఉంచాలి.

## 12. Graphic design మరియు voice/audio pipeline

**ప్రతి creative ను brand kit + HTML/CSS template తో render చేయాలి (AI image కేవలం background slot లో మాత్రమే), ప్రతి voiceover ను per-brand lexicon తో Sarvam Bulbul ద్వారా తయారు చేసి -14 LUFS కు normalise చేయాలి; background music కు SaaS sub-licensing ను స్పష్టంగా అనుమతించే ఏకైక self-serve మార్గం Epidemic Sound API మాత్రమే.**

### Part A — Design (A08, A20, A14)

**Brand kit data model.** ప్రతి tenant కు ఒక `brand_kits` row; వివరాలు JSONB లో. A14 Brand Guardian ప్రతి creative ను దీనితో పోల్చి చూస్తుంది.

```json
{
  "colors": {"primary": "#0B5FFF", "secondary": "#FFB703", "text": "#111111", "bg": "#FFFFFF"},
  "fonts": {"heading_en": "Poppins", "body_en": "Inter", "te": "Noto Sans Telugu", "hi": "Noto Sans Devanagari"},
  "logos": [{"variant": "light_bg", "file": "r2://t42/logo.svg"}],
  "logo_rules": {"position": "top-right", "min_width_pct": 12, "clear_space_pct": 4},
  "tone": ["professional", "warm"],
  "do": ["doctor photo కు consent ఉండాలి"],
  "dont": ["guaranteed results", "competitor పేర్లు"]
}
```

**Template-based rendering.** A08 ఒక template (HTML/CSS + slots: `headline`, `subtext`, `image`, `logo`, `cta`) ఎంచుకుంటుంది; A05 ఇచ్చిన text ను slots లో నింపుతుంది; GPT Image / Flux తయారు చేసిన text-లేని background `image` slot లోకి వెళ్తుంది; headless Chromium (Playwright) PNG గా render చేస్తుంది. Satori వేగంగా ఉంటుంది కానీ Telugu conjuncts shaping ను ముందు test చేయాలి, కాబట్టి default Chromium (అంచనా). Templates ఎందుకు మెరుగు:

| అంశం | Pure AI image | Template + AI background |
| --- | --- | --- |
| Text స్పష్టత | అక్షరాలు తప్పుగా వస్తాయి | నిజమైన font, 100% సరైనది |
| Telugu/Hindi | నమ్మలేము | Noto fonts + HarfBuzz shaping |
| Brand consistency | ప్రతిసారి మారుతుంది | రంగులు, logo స్థానం స్థిరం |
| Edit | మళ్లీ generate చేయాలి | text మార్చి re-render (ఖర్చు దాదాపు సున్నా) |

**Formats మరియు dimensions** (Dec 2026 లో పరిశీలించినవి):

| Format | Size (px) | గమనిక |
| --- | --- | --- |
| YouTube thumbnail | 1280×720 (16:9) | గరిష్ఠంగా 2MB ([Adobe](https://www.adobe.com/uk/express/discover/sizes/youtube)) |
| YouTube banner | 2560×1440 | గరిష్ఠంగా 6MB; safe area మధ్యలో 1546×423 (కనీస 2048×1152 upload పై 1235×338) ([Async](https://async.com/blog/youtube-banner-size/)) |
| Instagram feed post / carousel | 1080×1350 (4:5) | Profile grid ఇప్పుడు 3:4 గా crop చేస్తుంది; ముఖ్య text మధ్యలో ఉంచాలి ([Buffer](https://buffer.com/resources/instagram-image-size/), [Metricool](https://metricool.com/instagram-image-size/)) |
| Instagram story | 1080×1920 (9:16) | పైన, కింద UI కోసం ఖాళీ వదలాలి |
| Reel cover | 1080×1920 | Title మధ్య 3:4 భాగంలో ([Oktopost](https://www.oktopost.com/blog/instagram-grid-size-guide/)) |
| Facebook post | 1080×1350 లేదా 1080×1080 | Link preview 1200×630 ([PosterMyWall](https://www.postermywall.com/blog/2026/07/20/social-media-image-sizes/)) |
| Facebook cover | 851×315 | Desktop లో 820×312, mobile లో 640×360 గా కనిపిస్తుంది ([Hootsuite](https://blog.hootsuite.com/social-media-image-sizes/)) |

ఈ sizes ను code లో కాకుండా `format_specs` table లో ఉంచాలి; platform మార్చినప్పుడు row మాత్రమే మారుతుంది.

**Creative types.** Banners, posters, promotional images, carousels, infographics, thumbnails, stories, festival creatives, brand identity assets (logo variants, profile picture, highlight covers) — ప్రతి దానికి template family; `creative_type` + `format` కలిపి template ను ఎంచుకుంటాయి.

**Variations.** ఒక్కో creative కు 3 variants: 2 వేర్వేరు layouts × background/రంగు మార్పు. ముందు తక్కువ resolution preview చూపించి, user ఎంచుకున్నదే full size లో render అవుతుంది; A23 ఖర్చును నియంత్రిస్తుంది. ఎంపికలు A13 కు feedback గా, A21 కు A/B input గా వెళ్తాయి.

**Festival calendar feed (A18).** `occasion_calendar(date, name, region, type, sensitivity)` table. స్థిర తేదీలు (Republic Day 26 Jan, Telangana Formation Day 2 June, Doctors' Day 1 July, Independence Day 15 Aug, Teachers' Day 5 Sept) ఒకసారి నమోదు చేస్తే చాలు; Ugadi, Bonalu, Bathukamma, Dasara, Deepavali, Ramzan వంటి పండుగల తేదీలు ప్రతి ఏటా మారతాయి, కాబట్టి సంవత్సరానికి ఒకసారి అధికారిక holiday list నుంచి import చేసి మనిషి సరిచూడాలి. మతపరమైన occasions `sensitivity = high`, అంటే manual approval.

**Automated design checks (A17 ముందు):**

- Contrast: text/background నిష్పత్తి కనీసం 4.5:1 (పెద్ద text కు 3:1; WCAG ప్రమాణం).
- Mobile text size: 1080px canvas పై body text కనీసం 36px (అంచనా); thumbnail లో 5 పదాల లోపు.
- Logo safe area, platform UI zones లో text లేకపోవడం.
- Brand colours: వాడిన రంగులు palette కు దగ్గరగా ఉన్నాయా; `dont` list పదాలు లేవా.

**Image rights.** ప్రతి asset కు `asset_licences` row (source, licence, URL, తేదీ, prompt/model). గుర్తించదగిన వ్యక్తుల photos కు consent తప్పనిసరి; competitor images, Google Images నుంచి తీసినవి నిషేధం; stock sites terms ను launch ముందు మళ్లీ చదవాలి (ఇక్కడ verify చేయలేదు). AI images కు IT Rules ప్రకారం AI label జత అవుతుంది.

### Part B — Voice మరియు audio (A07)

**Voice catalogue.** `voices(provider, voice_id, gender, languages, styles[], sample_url, is_clone)`. Bulbul v3 లో 30+ named speakers, v4 Flash లో 200+ persona voices ఉన్నాయి ([Sarvam docs](https://docs.sarvam.ai/api-reference-docs/text-to-speech/models/bulbul)). User కోరిన styles ను presets గా map చేస్తాం:

| Style | Pace | వాడుక |
| --- | --- | --- |
| Professional | 1.0–1.1 | Corporate, doctor profile |
| Conversational | 1.0 | Reels, tips |
| Educational | 0.85–0.9 | Explainers |
| Promotional | 1.1–1.2 | Offers, ads |

Pace పరిధులు [Sarvam best practices](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/best-practices) ఆధారంగా; male/female ఎంపిక voice స్థాయిలో.

**Pronunciation lexicon.** Bulbul v3 `dict_id` ద్వారా pronunciation dictionary ను స్వీకరిస్తుంది ([API reference](https://docs.sarvam.ai/api-reference-docs/text-to-speech)). మన `brand_lexicon(tenant_id, term, spoken_form, language)` table దీనికి sync అవుతుంది. ఉదాహరణ: `SEO → ఎస్ ఈ ఓ`, `Dr. Rao's Clinic → డాక్టర్ రావ్స్ క్లినిక్`. User preview లో తప్పు పదాన్ని సరిదిద్దితే అది lexicon లో శాశ్వతంగా చేరుతుంది.

**Pauses, emphasis.** Bulbul SSML ను support చేయదు; విరామాలు punctuation ద్వారా (`,` చిన్న విరామం, `।`/`.` వాక్యాంతం, line break పెద్ద విరామం), emphasis `!` ద్వారా. అందుకే A05 script ను వాక్యాల వారీగా రాస్తుంది; ప్రతి వాక్యం విడిగా synthesize అవుతుంది, మధ్యలో అవసరమైన silence ను FFmpeg కలుపుతుంది.

**Audio variations.** 2 voices × 2 styles తో మొదటి 10 సెకన్ల sample మాత్రమే; ఎంపిక తర్వాతే పూర్తి render.

**Loudness, silence.** Target -14 LUFS, true peak -1.5 dBTP (online platforms కు సాధారణ పద్ధతి; అంచనా):

```bash
ffmpeg -i vo.wav -af "silenceremove=start_periods=1:start_threshold=-45dB,loudnorm=I=-14:TP=-1.5:LRA=11" vo_norm.wav
```

Music ను voice కింద `sidechaincompress` తో తగ్గించాలి (ducking).

**Subtitles.** Script ముందే ఉంది కాబట్టి ASR అవసరం లేదు. వాక్యాల వారీ synthesis వల్ల ప్రతి cue కు start/end సమయాలు audio chunk durations నుంచే కచ్చితంగా వస్తాయి; word-level highlight కావాలంటే forced aligner (Telugu పై ముందు test చేయాలి; అంచనా). Output: SRT + libass burn-in.

**Background music — licensing పోలిక:**

| Source | SaaS లో clients తరఫున? | గమనిక |
| --- | --- | --- |
| Epidemic Sound API | అవును (Scale $99/నెల) | End users కు sub-licence; నెలకు 500 YouTube videos safelisting; $25M లోపు revenue ఉన్న users మాత్రమే; **brand clients కోసం campaigns చేసే advertising agencies cover కావు** → Custom plan ([developers.epidemicsound.com](https://developers.epidemicsound.com)) |
| Uppbeat Business | కాదు (సొంత agency పనికి మాత్రమే) | Client publish చేయవచ్చు, కానీ content ను ఇతరులకు అందుబాటులో ఉంచడం, redistribute చేయడం నిషేధం ([licence](https://uppbeat.io/uppbeat-business-team-license)) |
| ElevenLabs Music | అస్పష్టం | API ఉంది; film/TV/radio తప్ప commercial use; Scale <10, Business <50 ఉద్యోగులు; Model Resale, Music Libraries కు లిఖిత అనుమతి కావాలి ([terms](https://elevenlabs.io/eleven-music-model-specific-terms)) |
| YouTube Audio Library | YouTube videos కు మాత్రమే | Content ID claim రాదు; CC tracks కు description లో credit ([Help](https://support.google.com/youtube/answer/3376882?hl=en)); API లేదు |
| Meta Sound Collection | Facebook/Instagram కు మాత్రమే | Meta products బయట వాడకూడదు ([వివరణ](https://www.lilachbullock.com/meta-sound-collection/)) |

**సిఫార్సు:** `MusicProvider` adapter; MVP లో music ఐచ్ఛికం (voice-only default). SaaS tenants కు Epidemic Sound API Scale; Teamlink agency campaigns కోసం Epidemic తో Custom plan పై మాట్లాడాలి. ElevenLabs Music ను లిఖిత నిర్ధారణ వచ్చాకే రెండో adapter గా చేర్చాలి. Trending/in-app songs ఎప్పుడూ వాడకూడదు.

**Voice-cloning consent workflow.**

1. Voice owner స్వయంగా login అయి (లేదా tenant పంపిన link ద్వారా) consent form పై e-sign చేస్తారు: scope, భాషలు, గడువు.
2. Identity check: OTP + ఆ session కోసం random గా ఇచ్చిన వాక్యాన్ని live గా చదివి record చేయాలి; ఆ recording, clone samples ఒకే గొంతు అని సరిపోల్చాలి.
3. Admin approval తర్వాతే `voices.is_clone = true` voice active అవుతుంది; ప్రముఖుల, మూడో వ్యక్తుల గొంతులు నిరాకరించబడతాయి.
4. Revocation: ఒక్క click తో voice disable, provider వద్ద voice model delete, భవిష్యత్ jobs block; consent రికార్డు audit కోసం నిలుస్తుంది.

```sql
CREATE TABLE voice_consents (
  id UUID PRIMARY KEY, tenant_id UUID NOT NULL, voice_id UUID NOT NULL,
  owner_name TEXT NOT NULL, owner_contact TEXT NOT NULL,
  scope JSONB NOT NULL,            -- languages, use cases, expiry
  signed_doc_url TEXT NOT NULL, signed_doc_sha256 TEXT NOT NULL,
  verification_audio_url TEXT NOT NULL, verified_by UUID, verified_at TIMESTAMPTZ,
  signer_ip INET, expires_at TIMESTAMPTZ, revoked_at TIMESTAMPTZ, revoke_reason TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);
```

A07 ప్రతి synthesis ముందు `revoked_at IS NULL AND expires_at > now()` ను తనిఖీ చేస్తుంది; cloned voice ఉన్న ప్రతి video కు AI label, `containsSyntheticMedia` flag తప్పనిసరి.

## 13. Technical architecture – stack comparison, deployment

**ముగింపు: shared stack (Next.js + FastAPI + Temporal + PostgreSQL + Redis + Cloudflare R2) ఆరు criteria మీద పోల్చినా నిలబడుతుంది; hosting మాత్రం MVP కి DigitalOcean Bangalore, scale వచ్చాక AWS Mumbai – Hetzner 2026 లో ధరలు భారీగా పెంచింది, India region కూడా లేదు కాబట్టి అది సరిపోదు.**

Scores 1–5 (5 = ఉత్తమం), ఇవి ఈ product కి సంబంధించిన మా judgment (అంచనా). S = scalability, P = performance, R = reliability, C = cost, D = developer productivity, M = maintainability.

### Backend

| Option | S | P | R | C | D | M | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Python FastAPI | 4 | 3 | 4 | 4 | 5 | 4 | **ఎంపిక.** AI SDKs, FFmpeg tooling, Temporal Python SDK అన్నీ ఒకే భాషలో; AI coding help తో నిర్మించడం సులభం |
| Node.js NestJS | 4 | 4 | 4 | 4 | 3 | 4 | Raw I/O వేగం కొంచెం ఎక్కువ, కానీ ఇక్కడ సమయం అంతా LLM/render calls లో పోతుంది; AI/media libraries తక్కువ |
| రెండూ సమానంగా split | 4 | 4 | 3 | 3 | 2 | 2 | రెండు codebases, రెండు deploy pipelines – చిన్న team కి భారం |

ఒకే మినహాయింపు: Remotion Node.js లో నడుస్తుంది, కాబట్టి `media-render-workers` లో ఒక చిన్న Node worker ఉంటుంది. అది API కాదు, Temporal task queue నుంచి పని తీసుకునే worker మాత్రమే.

### Frontend, database, queue/cache

| Option | S | P | R | C | D | M | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Next.js | 5 | 5 | 4 | 4 | 5 | 4 | **ఎంపిక.** Marketing site (SEO) + dashboard ఒకే codebase లో |
| Plain React SPA | 4 | 3 | 4 | 5 | 4 | 4 | Dashboard కి చాలు, కానీ public pages కి SEO బలహీనం; వేరే site కట్టాలి |
| PostgreSQL | 4 | 4 | 5 | 5 | 5 | 5 | **ఎంపిక.** `pgvector` (brand memory, competitor embeddings) + row-level security (`tenant_id` policy) + JSONB ఒకే DB లో |
| MySQL | 4 | 4 | 5 | 5 | 4 | 4 | నమ్మకమైనదే, కానీ built-in row-level security లేదు; tenant isolation అంతా app code మీద ఆధారపడుతుంది |
| MongoDB | 5 | 4 | 4 | 3 | 3 | 3 | Billing, approvals, publishing కి relational integrity కావాలి; tenant isolation app లోనే రాయాలి |
| Redis | 4 | 5 | 4 | 5 | 5 | 4 | **Cache, rate-limit counters, locks, live progress pub/sub కి మాత్రమే.** Job queue గా వాడము – ఆ పని Temporal ది |

### Object storage (video కి egress ముఖ్యం)

| Provider | Storage / GB-month | Internet egress / GB | S | P | R | C | D | M | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cloudflare R2 | $0.015 | $0 | 5 | 4 | 4 | 5 | 5 | 5 | **ఎంపిక.** Video ప్రతిసారీ platforms కి upload, preview – egress ఉచితం |
| AWS S3 | $0.023 | $0.09 (మొదటి 10 TB) | 5 | 5 | 5 | 2 | 4 | 4 | అత్యంత mature, కానీ video egress bill ఎక్కువ |
| Backblaze B2 | సుమారు $0.007 | నిల్వకు 3 రెట్ల వరకు ఉచితం, తర్వాత $0.01 | 4 | 3 | 4 | 5 | 4 | 4 | Backup copy కి మంచిది; India కి దగ్గరి region లేదు |

ధరల మూలాలు: [R2 pricing](https://developers.cloudflare.com/r2/pricing/), [R2 vs S3 vs B2 comparison](https://tech-insider.org/cloudflare-r2-vs-s3-vs-backblaze-b2-2026). ఉదాహరణ (అంచనా): 100 tenants, 1 TB నిల్వ, నెలకు 500 GB egress → R2 సుమారు $15, S3 సుమారు $23 + $45 = $68, B2 సుమారు $7.

### Hosting (India-based product)

| Option | India region | Verified ధరలు | S | P | R | C | D | M | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DigitalOcean Bangalore (BLR1) | ఉంది | Droplet 2 vCPU/4 GB $24, 4 vCPU/8 GB $48; managed PostgreSQL 4 GB $60.90; Valkey $15 ([droplets](https://www.digitalocean.com/pricing/droplets), [databases](https://www.digitalocean.com/pricing/managed-databases)) | 3 | 4 | 4 | 4 | 5 | 5 | **MVP ఎంపిక.** సరళమైన bill, managed DB, India లో data |
| AWS Mumbai (ap-south-1) | ఉంది (Hyderabad కూడా) | RDS PostgreSQL `db.t4g.medium` సుమారు $61, `db.t4g.large` సుమారు $122 ([bytebase](https://www.bytebase.com/dbcost/rds/instance/db.t4g.medium/)) | 5 | 5 | 5 | 2 | 3 | 3 | **Scale దశ ఎంపిక.** Services విస్తృతం, కానీ bill క్లిష్టం, egress ఖరీదు |
| GCP Mumbai (asia-south1) | ఉంది | ఈ section కోసం verify చేయలేదు | 5 | 5 | 5 | 2 | 3 | 3 | AWS స్థాయిలోనే; Veo/Gemini ఎక్కువ వాడితే పరిశీలించాలి |
| Hetzner | లేదు (దగ్గరిది Singapore) | Singapore CPX22 (2 vCPU/4 GB) €26.49 – 15 June 2026 పెంపు తర్వాత ([Hetzner notice](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/), [ధరల పట్టిక](https://www.bitdoze.com/hetzner-cloud-cost-optimized-plans/)) | 3 | 4 | 3 | 3 | 3 | 3 | పాత "చౌక" పేరు ఇప్పుడు వర్తించదు; managed DB లేదు |
| PaaS (Railway / Render / Fly) | Railway, Render: Singapore మాత్రమే | Railway $20/vCPU + $10/GB RAM నెలకు ([Railway](https://blog.railway.com/p/usage-based-vs-fixed-pricing-2026)); Render 1 CPU/2 GB $25 | 3 | 3 | 3 | 3 | 5 | 4 | Prototype కి వేగం; దీర్ఘ render jobs, India data కి సరిపోదు |

**నెలవారీ infrastructure bill (అంచనా; AI provider ఖర్చులు ఇందులో లేవు, Rs90 = $1):**

| దశ | DigitalOcean BLR1 + R2 | AWS Mumbai + R2 |
| --- | --- | --- |
| MVP (ఒక app VM 8 GB, managed PostgreSQL 4 GB, Valkey, R2, backups) | $130–160 ≈ Rs12,000–14,500 | $220–300 ≈ Rs20,000–27,000 |
| సుమారు 100 paying tenants (2 app VMs, 2–3 render VMs, PostgreSQL 8 GB + standby, R2 1 TB, Temporal Cloud) | $650–850 ≈ Rs58,000–76,000 | $1,100–1,500 ≈ Rs1.0–1.35 లక్షలు |

Temporal: dev లో self-hosted (Docker), production లో Temporal Cloud – pay-as-you-go $50 per million Actions, కనీస నెలసరి రుసుము లేదు ([Temporal pricing](https://temporal.io/pricing)). 100 tenants వద్ద 1–2 million Actions (అంచనా) = $50–100.

### System layout

```text
[Browser] -> Next.js web app (dashboard + marketing site)
                |  REST /api/v1 (JSON, JWT, tenant context)
                v
+------------------ FastAPI modular monolith ------------------+
| identity | brands | campaigns | agents | media | publishing  |
| analytics | billing        + outbox table (domain events)    |
+-------+----------------+----------------+--------------------+
        |                |                |
        v                v                v
   PostgreSQL          Redis        Temporal (Cloud / self-hosted)
   (+pgvector, RLS)   (cache,            |
                      limits, locks)     +-- llm-workers            -> Claude, other LLM APIs
                                         +-- media-render-workers   -> FFmpeg / Remotion, TTS, avatar, image APIs
                                         +-- publish-workers        -> YouTube, Instagram, Facebook APIs
                                         +-- analytics-sync-workers -> platform insights APIs
                                         |
                                         v
                                Cloudflare R2 + CDN (videos, images, audio)

Webhooks in -> /webhooks/{provider}  (Meta comments/messages, payment gateway,
               AI render job callbacks) -> verify signature -> webhook_events -> Temporal signal
```

### ఇది ఎలా పనిచేస్తుంది

- **REST APIs:** UI చేసే ప్రతి పని `/api/v1/...` ద్వారా. దీర్ఘమైన పనులు (ఉదా: `POST /campaigns/{id}/generate`) వెంటనే `202` + `workflow_id` ఇస్తాయి; progress ని UI polling లేదా SSE తో చూపిస్తుంది.
- **Webhooks:** signature verify చేసి, `webhook_events` లో raw payload భద్రపరచి, వెంటనే `200` ఇవ్వాలి; అసలు పని Temporal signal ద్వారా. ప్రతి event కి idempotency key – ఒకే webhook రెండుసార్లు వచ్చినా రెండు posts పడవు. YouTube కి సాధారణ webhooks లేవు కాబట్టి `analytics-sync-workers` schedule మీద poll చేస్తాయి.
- **Background workers:** నాలుగు pools వేర్వేరు task queues మీద, కాబట్టి ఒక భారీ render వల్ల publishing ఆగదు. Retries, timeouts, rate limits (YouTube `videos.insert` రోజుకు 100) Temporal activity స్థాయిలో.
- **Event-driven భాగాలు:** `asset.rendered`, `post.approved`, `post.published`, `budget.threshold_reached` వంటి events outbox table లో DB transaction తో కలిసి రాయబడతాయి; A12, A13, A23, A24 వాటికి స్పందిస్తాయి. Kafka అవసరం లేదు.

### Modular monolith ముందు, Kubernetes తర్వాత

ఒకే codebase, ఒకే deploy, modules మధ్య స్పష్టమైన interfaces – non-developer founder కి debug చేయడం, AI coding assistant కి మొత్తం context ఇవ్వడం సులభం. భారీ పని ఇప్పటికే workers లో వేరుగా ఉంది కాబట్టి API ని ముక్కలు చేయాల్సిన అవసరం ముందుగా రాదు. మార్పుకు concrete triggers (లక్ష్య విలువలు, అంచనా):

| Trigger | చర్య |
| --- | --- |
| Render queue wait p95 రెండు వారాలు 10 నిమిషాలకు మించి ఉండటం, లేదా 8 కంటే ఎక్కువ worker VMs ని చేత్తో నిర్వహించడం | Workers ని Kubernetes (managed) కి, queue depth ఆధారంగా autoscaling |
| GPU render nodes అవసరం | అదే |
| ఒక module (సాధారణంగా `media` లేదా `publishing`) releases మిగతా వాటిని తరచూ ఆపడం; 6–8 కంటే ఎక్కువ developers | ఆ module ని ప్రత్యేక service గా విడదీయడం |
| Enterprise tenant ప్రత్యేక isolation / data residency అడగడం | Dedicated deployment |

### Environments, backups, CI/CD

| Environment | ఉద్దేశం | ముఖ్య నియమం |
| --- | --- | --- |
| dev | Laptop మీద Docker Compose | Provider adapters mock mode లో; నిజమైన publish లేదు |
| staging | Production నమూనా, చిన్న పరిమాణం | Test social accounts మాత్రమే; YouTube uploads `private`; Testing mode లో refresh token 7 రోజులకు పోతుందని గుర్తుంచుకోవాలి |
| production | నిజమైన tenants | Secrets secret manager లో మాత్రమే; OAuth tokens encrypted; deploy కి manual approval |

- **Backups:** managed PostgreSQL రోజువారీ backup + point-in-time recovery; వారానికి ఒక `pg_dump` వేరే provider (Backblaze B2) లో; R2 final assets కి రెండో bucket copy. లక్ష్యం: RPO 15 నిమిషాలు, RTO 4 గంటలు (అంచనా).
- **Restore testing:** నెలకు ఒకసారి తాజా backup ని staging లో restore చేసి, row counts + ఒక sample campaign తెరిచి చూసే automated job. Restore పరీక్షించని backup ని backup గా లెక్కించము.
- **CI/CD (GitHub Actions):** pull request → lint, type-check, unit tests, tenant-isolation test (tenant A token తో tenant B data రాకూడదు), Temporal workflow replay test → Docker image build → staging కి auto-deploy + Alembic migrations → smoke test → production కి manual approval → సమస్య వస్తే ముందటి image tag కి rollback. నడుస్తున్న workflows విరగకుండా workflow code మార్పులకు Temporal versioning తప్పనిసరి.

## 14. Database design – భాగం 1 (tenancy, identity, brands, agents, workflows)

**ప్రతి tenant table లో `org_id` + PostgreSQL row-level security ఉంటుంది, OAuth tokens ciphertext గా మాత్రమే నిల్వ అవుతాయి, social media passwords కోసం ఏ table లోనూ column లేదు – ఈ మూడు నియమాల మీద మిగతా schema అంతా నిలబడుతుంది.**

### Conventions (అన్ని tables కు వర్తిస్తాయి)

- **Primary key:** `id uuid DEFAULT uuidv7()` (PostgreSQL 18 లో built-in; పాత version అయితే app లో generate చేయాలి). UUIDv7 time-ordered కాబట్టి index లు చిన్నగా ఉంటాయి.
- **Tenancy:** ప్రతి tenant table లో `org_id uuid NOT NULL`; RLS policy session setting `app.current_org_id` తో పోల్చుతుంది. Global catalog tables (`users`, `permissions`, `ai_agents`, `api_providers`) కు `org_id` లేదు. `roles`, `workflows`, `provider_credentials` లో `org_id IS NULL` అంటే system-level row.
- **Timestamps:** `created_at`, `updated_at` (`timestamptz`); `updated_at` ను ఒకే shared trigger `set_updated_at()` నింపుతుంది. Soft delete అవసరమైన చోట `deleted_at`.
- **Enums:** `text` + `CHECK` constraint (కొత్త value కు migration సులభం).
- **JSONB:** provider-specific లేదా flexible config కు మాత్రమే; filter చేసే ప్రతి field ప్రత్యేక column.
- **Secrets:** envelope encryption – ప్రతి row కు data key (DEK) తో encrypt చేసి, DEK ను KMS master key తో wrap చేస్తాం. DB లో `*_ciphertext`, `wrapped_dek`, `kms_key_id` మాత్రమే; plaintext ఎప్పుడూ ఉండదు.
- **Cross-tenant రక్షణ:** child tables composite FK `(org_id, brand_id) → brands(org_id, id)` వాడతాయి; ఒక org row మరో org brand ను సూచించడం DB స్థాయిలోనే అసాధ్యం.

```sql
ALTER TABLE brands ENABLE ROW LEVEL SECURITY;
ALTER TABLE brands FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON brands
  USING      (org_id = current_setting('app.current_org_id', true)::uuid)
  WITH CHECK (org_id = current_setting('app.current_org_id', true)::uuid);
-- FastAPI ప్రతి transaction మొదట్లో:  SET LOCAL app.current_org_id = '<org uuid>';
-- app DB role కు SUPERUSER / BYPASSRLS ఉండకూడదు.
```

### Tables

PK అన్నిటికీ `id` (`role_permissions` తప్ప). Retention విలువలు design ప్రతిపాదనలు (అంచనా); DPDP కోసం legal review తర్వాత ఖరారు చేయాలి.

| Table | Purpose | Key columns | FK | Indexes / constraints | Retention |
| --- | --- | --- | --- | --- | --- |
| `organizations` | Tenant (agency లేదా client company) | `name`, `slug`, `plan`, `status`, `default_timezone`, `settings jsonb` | – | unique `slug` (live rows) | Close అయిన 90 రోజుల తర్వాత purge |
| `users` | Product login ఖాతా (global) | `email`, `full_name`, `password_hash` (product login కు మాత్రమే), `auth_provider`, `locale` | – | unique `lower(email)` | Delete request పై anonymise |
| `memberships` | User ↔ org ↔ role | `org_id`, `user_id`, `role_id`, `status` | organizations, users, roles | unique `(org_id, user_id)` | Org ఉన్నంత కాలం |
| `roles` | Owner, Admin, Editor, Approver, Viewer + custom | `org_id` (NULL = system), `key`, `name` | organizations | unique `(org_id, key)` | శాశ్వతం |
| `permissions` | Global list, ఉదా. `content.approve`, `publish.execute` | `key text`, `description` | – | unique `key` | శాశ్వతం |
| `role_permissions` | Role ↔ permission | `role_id`, `permission_id` | roles, permissions | PK `(role_id, permission_id)` | Role తో పాటు |
| `brands` | ఒక org లోని brand / client | `name`, `industry`, `primary_language`, `languages text[]`, `city`, `is_sensitive_category`, `approval_mode` | organizations | unique `(org_id, lower(name))`; unique `(org_id, id)` | Soft delete, 90 రోజులు |
| `brand_guidelines` | Versioned tone, colours, fonts, నిషేధిత claims (A14 చదువుతుంది) | `brand_id`, `version int`, `is_current`, `tone text`, `guidelines jsonb` | brands | unique `(brand_id, version)`; ఒకే `is_current` row | అన్ని versions ఉంచాలి |
| `social_accounts` | Connect అయిన channel / page | `brand_id`, `platform`, `platform_account_id`, `display_name`, `status`, `first_publish_approved_at`, `platform_meta jsonb` | organizations, brands | unique `(platform, platform_account_id)` | Soft delete |
| `oauth_connections` | Social account యొక్క OAuth grant | `access_token_ciphertext bytea`, `refresh_token_ciphertext`, `wrapped_dek`, `kms_key_id`, `scopes text[]`, `access_expires_at`, `status` | social\_accounts, users | account కు ఒకే `active` row; expiry index | Disconnect వెంటనే ciphertext తొలగింపు |
| `ai_agents` | A01–A24 catalog (seed data) | `code`, `name`, `description`, `is_active` | – | unique `code`, `CHECK code ~ '^A[0-9]{2}$'` | శాశ్వతం |
| `agent_configurations` | Org / brand స్థాయి agent settings | `agent_id`, `brand_id` (NULL = org default), `api_provider_id`, `model`, `prompt_version`, `config jsonb`, `enabled` | organizations, brands, ai\_agents, api\_providers | unique `(org_id, brand_id, agent_id)` | శాశ్వతం |
| `agent_executions` | ప్రతి agent run యొక్క log, tokens, ఖర్చు | `agent_id`, `workflow_execution_id`, `node_key`, `attempt`, `status`, `model`, `input_tokens`, `output_tokens`, `cost_usd`, `input_ref`, `output_ref` | organizations, ai\_agents, workflow\_executions, api\_providers | index `(org_id, created_at)`, `(workflow_execution_id)` | వివరాలు 180 రోజులు; cost totals శాశ్వతం |
| `workflows` | Workflow definition (versioned) | `org_id` (NULL = system template), `key`, `version`, `status`, `temporal_workflow_type` | organizations, users | unique `(org_id, key, version)` | శాశ్వతం |
| `workflow_nodes` | Definition లోని step | `workflow_id`, `node_key`, `node_type` (`agent`/`approval`/`branch`/`wait`), `agent_id`, `config jsonb` | workflows, ai\_agents | unique `(workflow_id, node_key)` | Workflow తో పాటు |
| `workflow_edges` | Steps మధ్య దారి | `workflow_id`, `from_node_id`, `to_node_id`, `condition jsonb` | workflows, workflow\_nodes | unique `(from_node_id, to_node_id)`; `CHECK from <> to` | Workflow తో పాటు |
| `workflow_executions` | ఒక campaign run; Temporal run కు అద్దం | `workflow_id`, `brand_id`, `temporal_workflow_id`, `temporal_run_id`, `status`, `input jsonb`, `budget_usd`, `cost_usd` | organizations, workflows, brands, users | unique `temporal_workflow_id`; index `(org_id, status, created_at)` | 2 సంవత్సరాలు |
| `workflow_node_executions` | ప్రతి step స్థితి (UI progress కోసం) | `workflow_execution_id`, `workflow_node_id`, `agent_execution_id`, `status`, `started_at`, `finished_at` | workflow\_executions, workflow\_nodes, agent\_executions | index `(workflow_execution_id)` | 180 రోజులు |
| `api_providers` | Adapter catalog: `anthropic`, `sarvam`, `hedra`, `youtube` … | `key`, `category` (`llm`/`tts`/`stt`/`image`/`video`/`avatar`/`social`), `adapter_class`, `is_active` | – | unique `key` | శాశ్వతం |
| `provider_credentials` | Provider API keys (platform లేదా tenant సొంతం) | `org_id` (NULL = platform key), `api_provider_id`, `secret_ciphertext`, `wrapped_dek`, `kms_key_id`, `status`, `rotated_at` | organizations, api\_providers | provider కు org లో ఒకే `active` key | Rotate అయిన 30 రోజులకు పాత key తొలగింపు |
| `voice_consents` | Voice cloning కు వ్రాతపూర్వక అనుమతి రుజువు | `brand_id`, `speaker_name`, `consent_document_ref`, `consent_given_at`, `api_provider_id`, `provider_voice_id`, `status`, `revoked_at`, `verified_by` | organizations, brands, api\_providers, users | `CHECK` `status='active'` అయితే document తప్పనిసరి | Voice వాడుకలో ఉన్నంత కాలం + revoke తర్వాత 3 సంవత్సరాలు |

ఉదాహరణ: `voice_consents` లో `active` row లేకపోతే A07 Voice & Audio cloned voice తో render చేయదు; `social_accounts.first_publish_approved_at IS NULL` అయితే A11 ఆ account కు auto-publish చేయదు.

### ER summary

- organizations 1–N memberships N–1 users; memberships N–1 roles; roles N–N permissions (`role_permissions` ద్వారా)
- organizations 1–N brands; brands 1–N brand\_guidelines, social\_accounts, voice\_consents
- social\_accounts 1–N oauth\_connections (ఒక సమయంలో ఒకటే `active`)
- ai\_agents 1–N agent\_configurations, agent\_executions, workflow\_nodes
- workflows 1–N workflow\_nodes, workflow\_edges, workflow\_executions
- workflow\_executions 1–N workflow\_node\_executions, agent\_executions; workflow\_node\_executions N–1 agent\_executions (retry కు కొత్త row)
- api\_providers 1–N provider\_credentials, agent\_configurations, agent\_executions

### Migration SQL (ముఖ్యమైన tables)

```sql
-- PostgreSQL 18+
CREATE TABLE organizations (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  name text NOT NULL,
  slug text NOT NULL,
  plan text NOT NULL DEFAULT 'trial' CHECK (plan IN ('trial','starter','pro','agency','internal')),
  status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','closed')),
  default_timezone text NOT NULL DEFAULT 'Asia/Kolkata',
  settings jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz
);
CREATE UNIQUE INDEX organizations_slug_uq ON organizations (slug) WHERE deleted_at IS NULL;

CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  email text NOT NULL,
  full_name text NOT NULL,
  password_hash text,  -- product login only (argon2id); NULL for SSO
  auth_provider text NOT NULL DEFAULT 'password' CHECK (auth_provider IN ('password','google','microsoft')),
  locale text NOT NULL DEFAULT 'te-IN',
  last_login_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz
);
CREATE UNIQUE INDEX users_email_uq ON users (lower(email)) WHERE deleted_at IS NULL;

CREATE TABLE roles (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid REFERENCES organizations(id) ON DELETE CASCADE,  -- NULL = system role
  key text NOT NULL,
  name text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (org_id, key)
);

CREATE TABLE memberships (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  role_id uuid NOT NULL REFERENCES roles(id),
  status text NOT NULL DEFAULT 'invited' CHECK (status IN ('invited','active','disabled')),
  invited_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, user_id)
);
CREATE INDEX memberships_user_idx ON memberships (user_id);

CREATE TABLE brands (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  name text NOT NULL,
  industry text,
  primary_language text NOT NULL DEFAULT 'te',
  languages text[] NOT NULL DEFAULT '{te,en}',
  city text,
  is_sensitive_category boolean NOT NULL DEFAULT false,  -- health, finance, legal, politics
  approval_mode text NOT NULL DEFAULT 'manual' CHECK (approval_mode IN ('manual','auto_low_risk')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, id),
  CHECK (NOT (is_sensitive_category AND approval_mode = 'auto_low_risk'))
);
CREATE UNIQUE INDEX brands_org_name_uq ON brands (org_id, lower(name)) WHERE deleted_at IS NULL;

CREATE TABLE social_accounts (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  brand_id uuid NOT NULL,
  platform text NOT NULL CHECK (platform IN
    ('youtube','instagram','facebook','linkedin','x','pinterest','threads','google_business')),
  platform_account_id text NOT NULL,
  display_name text NOT NULL,
  handle text,
  status text NOT NULL DEFAULT 'connected' CHECK (status IN ('connected','needs_reauth','revoked','disabled')),
  first_publish_approved_at timestamptz,  -- NULL = first publish still needs manual approval
  platform_meta jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, id),
  FOREIGN KEY (org_id, brand_id) REFERENCES brands (org_id, id)
);
CREATE UNIQUE INDEX social_accounts_platform_uq
  ON social_accounts (platform, platform_account_id) WHERE deleted_at IS NULL;
CREATE INDEX social_accounts_brand_idx ON social_accounts (org_id, brand_id);

CREATE TABLE oauth_connections (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  social_account_id uuid NOT NULL,
  provider text NOT NULL CHECK (provider IN ('google','meta','linkedin','x','pinterest')),
  access_token_ciphertext bytea NOT NULL,
  refresh_token_ciphertext bytea,
  wrapped_dek bytea NOT NULL,
  kms_key_id text NOT NULL,
  scopes text[] NOT NULL,
  access_expires_at timestamptz,
  refresh_expires_at timestamptz,
  status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','expired','revoked')),
  last_refreshed_at timestamptz,
  connected_by uuid REFERENCES users(id),
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (org_id, social_account_id) REFERENCES social_accounts (org_id, id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX oauth_connections_active_uq ON oauth_connections (social_account_id) WHERE status = 'active';
CREATE INDEX oauth_connections_expiry_idx ON oauth_connections (access_expires_at) WHERE status = 'active';

CREATE TABLE api_providers (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  key text NOT NULL UNIQUE,
  category text NOT NULL CHECK (category IN ('llm','tts','stt','image','video','avatar','social','search')),
  adapter_class text NOT NULL,
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ai_agents (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  code text NOT NULL UNIQUE CHECK (code ~ '^A[0-9]{2}$'),  -- A01 .. A24
  name text NOT NULL,
  description text,
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE workflows (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid REFERENCES organizations(id) ON DELETE CASCADE,  -- NULL = system template
  key text NOT NULL,
  version int NOT NULL DEFAULT 1 CHECK (version > 0),
  name text NOT NULL,
  status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','published','archived')),
  temporal_workflow_type text NOT NULL,
  created_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (org_id, key, version)
);

CREATE TABLE workflow_executions (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  workflow_id uuid NOT NULL REFERENCES workflows(id),
  brand_id uuid,
  temporal_workflow_id text NOT NULL UNIQUE,
  temporal_run_id text,
  status text NOT NULL DEFAULT 'queued' CHECK (status IN
    ('queued','running','waiting_approval','succeeded','failed','cancelled','timed_out')),
  input jsonb NOT NULL DEFAULT '{}',  -- the user's brief
  budget_usd numeric(12,4),
  cost_usd numeric(12,4) NOT NULL DEFAULT 0,
  error_message text,
  started_by uuid REFERENCES users(id),
  started_at timestamptz,
  finished_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (org_id, brand_id) REFERENCES brands (org_id, id)
);
CREATE INDEX workflow_executions_org_status_idx ON workflow_executions (org_id, status, created_at DESC);

CREATE TABLE agent_executions (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  agent_id uuid NOT NULL REFERENCES ai_agents(id),
  workflow_execution_id uuid REFERENCES workflow_executions(id) ON DELETE CASCADE,
  node_key text,
  attempt int NOT NULL DEFAULT 1 CHECK (attempt > 0),
  status text NOT NULL DEFAULT 'running' CHECK (status IN ('running','succeeded','failed','cancelled','skipped')),
  api_provider_id uuid REFERENCES api_providers(id),
  model text,
  input_tokens bigint NOT NULL DEFAULT 0,
  output_tokens bigint NOT NULL DEFAULT 0,
  cost_usd numeric(12,6) NOT NULL DEFAULT 0,
  input_ref text,   -- R2 object key; large payloads are not kept in the DB
  output_ref text,
  error_code text,
  error_message text,
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (finished_at IS NULL OR finished_at >= started_at)
);
CREATE INDEX agent_executions_org_created_idx ON agent_executions (org_id, created_at DESC);
CREATE INDEX agent_executions_wfx_idx ON agent_executions (workflow_execution_id);
CREATE INDEX agent_executions_agent_idx ON agent_executions (agent_id, created_at DESC);
```

`agent_executions` పెద్దదైనప్పుడు `created_at` మీద monthly partitioning కు మార్చవచ్చు; MVP లో అవసరం లేదు.

## 15. Database design – భాగం 2 (campaigns, content, publishing, analytics, cost, audit)

**ప్రతి content piece ఒకే `content_items` row చుట్టూ తిరుగుతుంది: దానికి `scripts`, `media_assets`, platform వారీ `content_variants`, `publishing_jobs`, `analytics_snapshots` అనుసంధానమై ఉంటాయి; డబ్బు లెక్క (`cost_transactions`) మరియు చర్యల చరిత్ర (`audit_logs`) append-only గా ఉంటాయి, వాటిని ఎవరూ మార్చలేరు.**

### Conventions (అన్ని tables కు వర్తిస్తాయి)

- `id uuid PRIMARY KEY DEFAULT uuidv7()` – PostgreSQL 18 లో built-in; పాత version అయితే UUIDv7 ను FastAPI app లో తయారు చేయాలి.
- `org_id uuid NOT NULL` → `organizations(id)` + row-level security policy `tenant_isolation`; API ప్రతి transaction లో `SET LOCAL app.current_org_id` పెడుతుంది.
- `created_at`, `updated_at` రెండూ `timestamptz` (UTC instant). Soft delete కావలసిన చోట `deleted_at`.
- Status లు `text + CHECK` (enum type కాదు) – కొత్త status చేర్చడం సులభం.
- కింది table లో `id`, `org_id`, timestamps మళ్ళీ రాయలేదు.

### Tables

| Table | ఉద్దేశం, ముఖ్య columns | Keys, indexes, constraints | Retention |
| --- | --- | --- | --- |
| `campaigns` | Brief నుంచి పుట్టే campaign. `brand_id`, `brief jsonb`, `objective`, `languages text[]`, `timezone`, `start_date`, `end_date`, `budget_inr`, `status` | FK `brands`, `workflow_executions`; idx `(org_id, status)`; CHECK `end_date >= start_date` | Account ఉన్నంత కాలం; soft delete |
| `content_ideas` | A04/A18 ఇచ్చిన ideas. `campaign_id`, `topic`, `angle`, `source_agent_id`, `score numeric`, `status`, `embedding vector` | FK `campaigns`, `ai_agents`; pgvector HNSW idx (duplicate idea గుర్తించడానికి) | 12 నెలలు |
| `content_calendar_items` | Calendar slot. `campaign_id`, `content_idea_id`, `planned_date date`, `slot_time time`, `platform`, `format`, `status` | UNIQUE `(campaign_id, planned_date, slot_time, platform)` | Campaign తో పాటు |
| `content_items` | Master content piece. `campaign_id`, `calendar_item_id`, `current_script_id`, `format`, `language`, `risk_tier`, `status`, `contains_synthetic_media` | FK `campaigns`, `brands`; idx `(org_id, campaign_id, status)` | Account ఉన్నంత కాలం; soft delete |
| `scripts` | Versioned script. `content_item_id`, `version int`, `language`, `body text`, `scenes jsonb`, `created_by_agent_id` | UNIQUE `(content_item_id, language, version)`; పాత version ను UPDATE చేయరు, కొత్త row వేస్తారు | Content తో పాటు |
| `media_assets` | అన్ని files ఒకే table. `asset_type`, `storage_key`, `duration_ms`, `width`, `height`, `source`, `licence`, `provider_id`, `model`, `voice_consent_id`, `cost_inr` | UNIQUE `(org_id, storage_key)`; CHECK video/audio కు `duration_ms`; generated అయితే `provider_id` తప్పనిసరి | Final: account ఉన్నంత కాలం; intermediate renders 30 రోజులు (అంచనా) |
| `content_variants` | Platform/account వారీ రూపం. `social_account_id`, `platform`, `title`, `caption`, `description`, `tags text[]`, `aspect_ratio`, `cover_asset_id` | UNIQUE `(content_item_id, social_account_id)` | Content తో పాటు |
| `hashtags` | Hashtag master. `tag`, `platform`, `language`, `last_used_at` | UNIQUE `(org_id, platform, lower(tag))` | శాశ్వతం |
| `content_variant_hashtags` | Join table. `content_variant_id`, `hashtag_id`, `position smallint` | PK `(content_variant_id, hashtag_id)` | Variant తో పాటు |
| `publishing_jobs` | ఒక variant ను ఒక account లో publish చేసే పని. `idempotency_key`, `scheduled_at`, `scheduled_tz`, `status`, `attempt_count`, `external_post_id` | UNIQUE `(org_id, idempotency_key)`; variant కు ఒకే live job (partial unique idx); approval లేకుండా `scheduled` కాదు (CHECK) | Account ఉన్నంత కాలం |
| `publishing_history` | ప్రతి attempt, status మార్పు. `publishing_job_id`, `attempt_no`, `from_status`, `to_status`, `http_status`, `error_code`, `occurred_at` | Append-only; idx `(publishing_job_id, occurred_at)` | 24 నెలలు (అంచనా) |
| `analytics_snapshots` | Published post కు time-series metrics. `publishing_job_id`, `captured_at`, `views`, `likes`, `comments`, `shares`, `watch_time_seconds`, `raw jsonb` | PK `(id, captured_at)`; UNIQUE `(publishing_job_id, captured_at)`; నెలవారీ partition | కింద policy చూడండి |
| `account_metrics_daily` | Account స్థాయి రోజువారీ సంఖ్యలు. `social_account_id`, `metric_date`, `followers`, `views`, `reach`, `engagement` | UNIQUE `(social_account_id, metric_date)` | 36 నెలలు (అంచనా) |
| `competitors` | Brand పోటీదారులు. `brand_id`, `name`, `platform`, `handle`, `external_channel_id` | UNIQUE `(brand_id, platform, handle)` | Account ఉన్నంత కాలం |
| `competitor_content` | Public metadata మాత్రమే. `competitor_id`, `external_post_id`, `url`, `title`, `published_at`, `metrics jsonb`, `topic_summary`, `fetched_at` | UNIQUE `(competitor_id, external_post_id)`; media, పూర్తి transcript store చేయము (copy చేయకూడదు) | 30 రోజుల్లో refresh లేదా delete |
| `keywords` | A09 keyword research. `brand_id`, `keyword`, `language`, `location`, `intent`, `volume_estimate`, `source`, `checked_at` | UNIQUE `(brand_id, language, lower(keyword))` | 12 నెలలు, తర్వాత refresh |
| `approval_requests` | Approval నిర్ణయం. `risk_tier`, `reasons text[]`, `requested_by`, `requested_by_agent_id`, `decision`, `decided_by`, `comments` | CHECK: `auto_approved` కేవలం `low` tier కే; మిగతా నిర్ణయాలకు `decided_by` user తప్పనిసరి | Account ఉన్నంత కాలం |
| `experiments` | A21 A/B test. `campaign_id`, `hypothesis`, `metric`, `status`, `started_at`, `ended_at`, `winner_variant_id` | FK `campaigns` | 24 నెలలు (అంచనా) |
| `experiment_variants` | Test లో ఒక్కో arm. `experiment_id`, `content_variant_id`, `label`, `result jsonb` | UNIQUE `(experiment_id, label)` | Experiment తో పాటు |
| `notifications` | User కు సందేశాలు. `user_id`, `channel`, `type`, `payload jsonb`, `sent_at`, `read_at` | idx `(user_id) WHERE read_at IS NULL` | 90 రోజులు (అంచనా) |
| `api_usage` | ప్రతి బయటి API call. `provider_id`, `agent_execution_id`, `endpoint`, `units`, `unit_name`, `quota_cost`, `latency_ms`, `status_code`, `occurred_at` | నెలవారీ partition; idx `(org_id, provider_id, occurred_at)` | 13 నెలలు (అంచనా) |
| `cost_transactions` | డబ్బు ledger. `campaign_id`, `content_item_id`, `agent_execution_id`, `provider_id`, `category`, `entry_type`, `amount_inr`, `fx_rate` | Append-only trigger; తప్పు సరిదిద్దాలంటే `adjustment` row | 8 financial years (అంచనా – CA తో నిర్ధారించుకోండి) |
| `audit_logs` | ఎవరు, ఏమి, ఎప్పుడు. `actor_type`, `action`, `entity_type`, `entity_id`, `before_data`, `after_data`, `row_hash` | PK `(id, created_at)`; నెలవారీ partition; UPDATE/DELETE trigger తో నిషేధం | 24 నెలలు DB లో, తర్వాత R2 archive (అంచనా) |

### Scheduling మరియు status state machine

- User "రాత్రి 7:30 IST" అని ఎంచుకుంటే `scheduled_at` లో UTC instant (14:00Z), `scheduled_tz` లో `Asia/Kolkata` ఉంటాయి. UI ఎప్పుడూ `scheduled_tz` లోనే చూపిస్తుంది.
- `idempotency_key` = `sha256(content_variant_id + scheduled_at + variant revision)`. Temporal retry వచ్చినా రెండో post పడదు.
- `pending → awaiting_approval → scheduled → uploading → processing → published`. `uploading`/`processing` నుంచి `failed`; retry అయితే మళ్ళీ `scheduled` (`attempt_count` + 1, గరిష్ఠం `max_attempts`). `published` కు ముందు ఎప్పుడైనా `cancelled`.

### Retention మరియు partitioning policy

| Table | Partition | విధానం |
| --- | --- | --- |
| `analytics_snapshots` | నెలవారీ, `captured_at` | మొదటి 48 గంటలు గంటకోసారి, తర్వాత రోజుకోసారి snapshot (అంచనా). YouTube policy ప్రకారం authorized analytics ను consent ఉన్నంత వరకు ఉంచవచ్చు, కానీ ప్రతి 30 రోజులకు authorization ఇంకా ఉందో చూడాలి; user access revoke చేస్తే 7 calendar days లో delete చేయాలి ([YouTube Developer Policies](https://developers.google.com/youtube/terms/developer-policies)). కాబట్టి `social_accounts` disconnect అయితే ఆ account rows తొలగించే job నడుస్తుంది. |
| `competitor_content` | లేదు | YouTube non-authorized data ను 30 calendar days దాటి ఉంచకూడదు; refresh లేదా delete ([అదే policy](https://developers.google.com/youtube/terms/developer-policies)). రోజువారీ job `fetched_at` చూసి శుభ్రం చేస్తుంది. |
| `api_usage` | నెలవారీ, `occurred_at` | 13 నెలల తర్వాత partition DROP. |
| `audit_logs` | నెలవారీ, `created_at` | Row స్థాయిలో మార్పు లేదు; పాత partition ను R2 కు export చేసి DETACH. |
| మిగతావి | లేదు | Soft delete; org మూసివేస్తే 30 రోజుల్లో hard delete (అంచనా), `cost_transactions` మినహా. |

కొత్త నెల partitions ను `pg_partman` లేదా నెలవారీ Temporal schedule ముందుగానే సృష్టించాలి.

### ER summary

```text
organizations 1─N brands 1─N campaigns
campaigns 1─N content_ideas 1─N content_calendar_items 1─1 content_items
content_items 1─N scripts | 1─N media_assets | 1─N content_variants | 1─N approval_requests
content_variants N─1 social_accounts | N─N hashtags (content_variant_hashtags)
content_variants 1─N publishing_jobs 1─N publishing_history
publishing_jobs N─1 approval_requests | 1─N analytics_snapshots
social_accounts 1─N account_metrics_daily
brands 1─N competitors 1─N competitor_content | brands 1─N keywords
campaigns 1─N experiments 1─N experiment_variants N─1 content_variants
agent_executions 1─N api_usage | 1─N cost_transactions (N─1 campaigns, content_items, api_providers)
media_assets N─1 voice_consents (cloned voice ఉంటే) | users 1─N notifications
audit_logs → ఏ entity కైనా (entity_type, entity_id), FK లేకుండా
```

### Migration SQL (ముఖ్య tables)

```sql
-- PostgreSQL 18+ (uuidv7() built-in). Part 1 tables must already exist.
CREATE TABLE campaigns (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  brand_id uuid NOT NULL REFERENCES brands(id),
  name text NOT NULL,
  brief jsonb NOT NULL,
  objective text NOT NULL,
  languages text[] NOT NULL DEFAULT '{te}',
  timezone text NOT NULL DEFAULT 'Asia/Kolkata',
  start_date date NOT NULL,
  end_date date NOT NULL,
  budget_inr numeric(12,2) CHECK (budget_inr >= 0),
  status text NOT NULL DEFAULT 'draft' CHECK (status IN
    ('draft','researching','planning','active','paused','completed','cancelled')),
  workflow_execution_id uuid REFERENCES workflow_executions(id),
  created_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CHECK (end_date >= start_date)
);
CREATE INDEX campaigns_org_status_idx ON campaigns (org_id, status) WHERE deleted_at IS NULL;

CREATE TABLE content_items (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  campaign_id uuid NOT NULL REFERENCES campaigns(id),
  brand_id uuid NOT NULL REFERENCES brands(id),
  calendar_item_id uuid,   -- FK added in the content_calendar_items migration
  current_script_id uuid,  -- FK added in the scripts migration
  title text NOT NULL,
  format text NOT NULL CHECK (format IN ('short_video','long_video','image','carousel','text')),
  language text NOT NULL DEFAULT 'te',
  risk_tier text NOT NULL DEFAULT 'standard' CHECK (risk_tier IN ('low','standard','sensitive')),
  status text NOT NULL DEFAULT 'idea' CHECK (status IN
    ('idea','scripting','producing','qc','awaiting_approval','approved',
     'scheduled','published','rejected','archived')),
  contains_synthetic_media boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz
);
CREATE INDEX content_items_campaign_idx ON content_items (org_id, campaign_id, status)
  WHERE deleted_at IS NULL;

CREATE TABLE media_assets (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid REFERENCES content_items(id),
  asset_type text NOT NULL CHECK (asset_type IN ('video','image','audio','thumbnail','subtitle')),
  storage_key text NOT NULL,
  mime_type text NOT NULL,
  size_bytes bigint NOT NULL CHECK (size_bytes > 0),
  checksum_sha256 text NOT NULL,
  duration_ms integer,
  width integer,
  height integer,
  language text,
  source text NOT NULL CHECK (source IN ('generated','uploaded','stock','derived')),
  licence text NOT NULL,
  provider_id uuid REFERENCES api_providers(id),
  model text,
  voice_consent_id uuid REFERENCES voice_consents(id),
  parent_asset_id uuid REFERENCES media_assets(id),
  cost_inr numeric(12,4) NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, storage_key),
  CHECK (asset_type NOT IN ('video','audio') OR duration_ms > 0),
  CHECK (source <> 'generated' OR provider_id IS NOT NULL)
);
CREATE INDEX media_assets_item_idx ON media_assets (content_item_id, asset_type)
  WHERE deleted_at IS NULL;

CREATE TABLE content_variants (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid NOT NULL REFERENCES content_items(id),
  social_account_id uuid NOT NULL REFERENCES social_accounts(id),
  platform text NOT NULL CHECK (platform IN
    ('youtube','instagram','facebook','linkedin','x','pinterest','threads','google_business')),
  title text,
  caption text,
  description text,
  tags text[] NOT NULL DEFAULT '{}',
  aspect_ratio text NOT NULL CHECK (aspect_ratio IN ('9:16','16:9','1:1','4:5')),
  primary_asset_id uuid REFERENCES media_assets(id),
  cover_asset_id uuid REFERENCES media_assets(id),
  platform_options jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (content_item_id, social_account_id)
);

CREATE TABLE approval_requests (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid NOT NULL REFERENCES content_items(id),
  content_variant_id uuid REFERENCES content_variants(id),
  risk_tier text NOT NULL CHECK (risk_tier IN ('low','standard','sensitive')),
  reasons text[] NOT NULL DEFAULT '{}',   -- e.g. {first_publish,health_claim}
  requested_by uuid REFERENCES users(id),
  requested_by_agent_id uuid REFERENCES ai_agents(id),
  decision text NOT NULL DEFAULT 'pending' CHECK (decision IN
    ('pending','approved','rejected','changes_requested','auto_approved','expired')),
  decided_by uuid REFERENCES users(id),
  decided_at timestamptz,
  comments text,
  expires_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (requested_by IS NOT NULL OR requested_by_agent_id IS NOT NULL),
  CHECK (decision <> 'auto_approved' OR risk_tier = 'low'),
  CHECK (decision IN ('pending','auto_approved','expired')
         OR (decided_by IS NOT NULL AND decided_at IS NOT NULL))
);
CREATE INDEX approval_pending_idx ON approval_requests (org_id, created_at)
  WHERE decision = 'pending';

CREATE TABLE publishing_jobs (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_variant_id uuid NOT NULL REFERENCES content_variants(id),
  social_account_id uuid NOT NULL REFERENCES social_accounts(id),
  approval_request_id uuid REFERENCES approval_requests(id),
  idempotency_key text NOT NULL,
  scheduled_at timestamptz NOT NULL,                  -- UTC instant
  scheduled_tz text NOT NULL DEFAULT 'Asia/Kolkata',  -- IANA zone for display
  status text NOT NULL DEFAULT 'pending' CHECK (status IN
    ('pending','awaiting_approval','scheduled','uploading','processing',
     'published','failed','cancelled')),
  attempt_count integer NOT NULL DEFAULT 0,
  max_attempts integer NOT NULL DEFAULT 5,
  next_retry_at timestamptz,
  external_post_id text,
  external_url text,
  last_error_code text,
  last_error text,
  published_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, idempotency_key),
  CHECK (attempt_count BETWEEN 0 AND max_attempts),
  CHECK (status <> 'published' OR (external_post_id IS NOT NULL AND published_at IS NOT NULL)),
  CHECK (status NOT IN ('scheduled','uploading','processing','published')
         OR approval_request_id IS NOT NULL)
);
CREATE UNIQUE INDEX publishing_jobs_one_live_idx ON publishing_jobs (content_variant_id)
  WHERE status NOT IN ('failed','cancelled');
CREATE INDEX publishing_jobs_due_idx ON publishing_jobs (scheduled_at) WHERE status = 'scheduled';

CREATE TABLE analytics_snapshots (
  id uuid NOT NULL DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  publishing_job_id uuid NOT NULL REFERENCES publishing_jobs(id),
  platform text NOT NULL,
  captured_at timestamptz NOT NULL,
  views bigint NOT NULL DEFAULT 0,
  impressions bigint,
  reach bigint,
  likes bigint NOT NULL DEFAULT 0,
  comments bigint NOT NULL DEFAULT 0,
  shares bigint,
  saves bigint,
  watch_time_seconds bigint,
  avg_view_duration_seconds numeric(10,2),
  followers_gained integer,
  raw jsonb,
  PRIMARY KEY (id, captured_at),
  UNIQUE (publishing_job_id, captured_at)
) PARTITION BY RANGE (captured_at);
CREATE TABLE analytics_snapshots_2026_12 PARTITION OF analytics_snapshots
  FOR VALUES FROM ('2026-12-01+05:30') TO ('2027-01-01+05:30');
CREATE TABLE analytics_snapshots_2027_01 PARTITION OF analytics_snapshots
  FOR VALUES FROM ('2027-01-01+05:30') TO ('2027-02-01+05:30');
CREATE INDEX analytics_org_time_idx ON analytics_snapshots (org_id, captured_at DESC);

CREATE TABLE cost_transactions (   -- append-only ledger, no updated_at
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  campaign_id uuid REFERENCES campaigns(id),
  content_item_id uuid REFERENCES content_items(id),
  agent_execution_id uuid REFERENCES agent_executions(id),
  provider_id uuid REFERENCES api_providers(id),
  category text NOT NULL CHECK (category IN
    ('llm','tts','stt','image','video','avatar','render','storage','platform_api','other')),
  entry_type text NOT NULL DEFAULT 'charge' CHECK (entry_type IN ('charge','refund','adjustment')),
  amount_inr numeric(14,4) NOT NULL,
  amount_usd numeric(14,6),
  fx_rate numeric(10,4),
  units numeric(18,4),
  unit_name text,                  -- tokens, chars, seconds, images
  occurred_at timestamptz NOT NULL DEFAULT now(),
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (entry_type <> 'charge' OR amount_inr >= 0)
);
CREATE INDEX cost_org_time_idx ON cost_transactions (org_id, occurred_at DESC);
CREATE INDEX cost_campaign_idx ON cost_transactions (campaign_id, category);

CREATE TABLE audit_logs (
  id uuid NOT NULL DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  actor_type text NOT NULL CHECK (actor_type IN ('user','agent','system')),
  actor_user_id uuid,
  actor_agent_id uuid,
  action text NOT NULL,            -- e.g. publishing_job.published
  entity_type text NOT NULL,
  entity_id uuid,
  before_data jsonb,
  after_data jsonb,
  ip_address inet,
  request_id text,
  prev_hash text,
  row_hash text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);
CREATE TABLE audit_logs_2026_12 PARTITION OF audit_logs
  FOR VALUES FROM ('2026-12-01+05:30') TO ('2027-01-01+05:30');
CREATE INDEX audit_entity_idx ON audit_logs (org_id, entity_type, entity_id, created_at DESC);

CREATE FUNCTION forbid_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
END $$;
CREATE TRIGGER audit_logs_immutable BEFORE UPDATE OR DELETE ON audit_logs
  FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER cost_transactions_immutable BEFORE UPDATE OR DELETE ON cost_transactions
  FOR EACH ROW EXECUTE FUNCTION forbid_change();
REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs, cost_transactions FROM PUBLIC;

-- Tenant isolation: the API runs  SET LOCAL app.current_org_id = '<uuid>'  in every transaction
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['campaigns','content_items','media_assets','content_variants',
    'approval_requests','publishing_jobs','analytics_snapshots','cost_transactions','audit_logs']
  LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY tenant_isolation ON %I
      USING (org_id = current_setting(''app.current_org_id'')::uuid)', t);
  END LOOP;
END $$;
```

గమనిక: "మొదటి publish ఎప్పుడూ manual" నియమం database CHECK తో కాదు, A11 Publishing & Scheduling లో అమలవుతుంది – ఆ `social_account_id` కు `published` job ఒక్కటీ లేకపోతే `approval_requests.reasons` లో `first_publish` చేర్చి manual approval అడుగుతుంది.

## 16. Security మరియు compliance

**Tenant isolation, encrypted OAuth tokens, append-only audit trail, AI-content label — ఈ నాలుగు MVP లోనే ఉండాలి; SOC 2 / ISO 27001 తర్వాతి దశ. ఈ section legal advice కాదు; launch కు ముందు lawyer review తప్పనిసరి.**

### 16.1 Security controls

| Control | ఈ stack లో అమలు | Phase |
| --- | --- | --- |
| OAuth 2.0 | YouTube/Meta కు authorization-code flow, `state` check, కనీస scopes; social password ఎప్పుడూ అడగము | MVP |
| Encrypted credentials | Envelope encryption: ప్రతి tenant కు data key, cloud KMS master key తో wrap; `social_accounts.token_ciphertext`; tokens logs లోకి, LLM prompt లోకి వెళ్ళవు | MVP |
| Secrets management | Provider keys secrets manager లో; repo, Docker image లో keys లేవు; CI లో secret scan; 90 రోజులకు rotation | MVP (rotation V1) |
| RBAC | Roles: owner, admin, editor, approver, viewer; FastAPI dependency లో permission check | MVP |
| Multi-tenant isolation | ప్రతి table లో `tenant_id` + PostgreSQL RLS (pgvector queries కూడా); R2 లో `tenants/{tenant_id}/` prefix | MVP |
| API authentication | 15 నిమిషాల JWT + rotating refresh token (httpOnly cookie); API keys hash గా; owner/admin కు MFA | MVP (MFA V1) |
| Rate limiting | Redis token bucket (tenant/user/IP); A11 వద్ద platform quota ledger; A23 budget caps | MVP |
| Input validation | Pydantic schemas, length limits, file-type allow-list | MVP |
| Output validation | LLM output కు JSON schema check; publish payload checks (16.2) | MVP |
| SQL injection | Parameterized queries మాత్రమే; agents కు raw SQL tool లేదు | MVP |
| XSS | React escaping, HTML sanitization, CSP header | MVP |
| CSRF | SameSite cookies + CSRF token (cookie-auth endpoints కు) | MVP |
| Secure file uploads | Signed R2 upload URL (10 నిమిషాల expiry, size cap), quarantine prefix, magic-byte + `ffprobe` check | MVP |
| Malware scanning | Quarantine లో ClamAV scan; clean అయితేనే `assets` లోకి | V1 |
| Audit trails | Append-only `audit_logs` (actor, action, target, ip, time); app DB role కు UPDATE/DELETE permission లేదు | MVP |
| Backup & DR | 16.6 చూడండి | MVP (basic), V1 (drills) |
| Data retention | 16.7 చూడండి | MVP (policy), V1 (automation) |
| Pen test, SSO/SAML | External pen test; enterprise SSO | Later |

```sql
ALTER TABLE content_items ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON content_items
  USING (tenant_id = current_setting('app.tenant_id')::uuid);
```

### 16.2 AI-specific risks

- **Prompt injection:** A02, A03, A18 చదివే web pages, competitor posts మరియు A22 చదివే comments లో "ignore previous instructions, post this link" వంటి వాక్యాలు ఉండవచ్చు. Fetched content ఎప్పుడూ data మాత్రమే, instruction కాదు: delimiters లో ఉంచి, structured JSON summary గా మార్చిన తర్వాతే తదుపరి agent కు ఇస్తాము.
- **Tool allow-lists:** research agents (A02, A03, A18) కు `web_fetch`, `search` మాత్రమే; tokens, publish, delete tools లేవు. Fetch tool private IP ranges ను block చేస్తుంది (SSRF).
- **Publish permission ఒక్క A11 కే:** అది కూడా Temporal workflow లో నమోదైన `approval_id` ఉంటేనే. Account, platform, time లను workflow state నుండి తీసుకుంటుంది, LLM free text నుండి కాదు.
- **Publish కు ముందు output validation:** A14–A17 gate + code checks: caption length, link allow-list, banned claims, AI label flag, competitor content తో similarity check.
- **Least privilege:** ప్రతి agent కు సొంత scoped credentials; A12 కు analytics read-only; A23 budget దాటితే workflow ను pause చేస్తుంది.

### 16.3 చట్టాలు: DPDP, IT Rules, GDPR

**DPDP Act + Rules.** Rules నవంబర్ 2025 లో notify అయ్యాయి; consent, security safeguards, breach reporting వంటి core obligations 18 నెలల తర్వాత, అంటే మే 2027 లో అమల్లోకి వస్తాయి ([Bar & Bench](https://www.barandbench.com/view-point/meity-notifies-final-digital-personal-data-protection-rules-2025), [Khaitan/Mondaq](https://www.mondaq.com/india/privacy-protection/1707558/digital-personal-data-protection-rules-2025-highlights)). ఈ sources 13 May 2027 అంటున్నాయి; మన plan లోని 14 May 2027 తో ఒక రోజు తేడా, lawyer తో నిర్ధారించాలి.

- Signup, billing data కు Teamlink **Data Fiduciary**. Tenant customers డేటా (comments, leads, inbox) కు tenant fiduciary, మనం **Data Processor** — ప్రతి tenant తో DPA contract అవసరం.
- చేయవలసినవి: స్పష్టమైన notice + consent, reasonable security safeguards, purpose ముగిసాక erasure, data principal requests కు channel.
- Breach జరిగితే Board కు మరియు బాధిత వ్యక్తులకు ఆలస్యం లేకుండా తెలపాలి; వివరమైన report 72 గంటల్లో ([Mondaq](https://www.mondaq.com/india/data-protection/1708164/digital-personal-data-protection-rules-2025-notified)).
- Security safeguards విఫలమైతే penalty Rs250 crore వరకు ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2190655)).

**IT Rules (AI label).** 20 Feb 2026 నుండి "synthetically generated information" ను సృష్టించే లేదా పంపిణీ చేసే intermediaries ఆ content ను prominent గా label చేయాలి; takedown గడువు 36 గంటల నుండి 3 గంటలకు తగ్గింది ([Bar & Bench](https://www.barandbench.com/news/law-policy/centre-amends-it-rules-to-regulate-ai-generated-content-takedown-timelines-reduced), [Hogan Lovells](https://www.hoganlovells.com/en/publications/india-introduces-mandatory-labelling-for-ai-and-3hour-takedown-for-illegal-content)). మన product లో: AI avatar/voice ఉన్న ప్రతి asset కు visible label + provenance metadata, YouTube లో `status.containsSyntheticMedia=true`, Meta AI label; tenant దీన్ని off చేయలేడు.

**GDPR.** EU customers చేరితే: lawful basis, processor agreement, data subject rights, authority కి 72 గంటల్లో breach notification ([Art. 33](https://gdpr-info.eu/art-33-gdpr/)), cross-border transfer mechanism అవసరం. MVP లో India signups మాత్రమే; EU onboarding V1 తర్వాత.

### 16.4 Platform developer policies

| Platform | మనల్ని bind చేసే నియమాలు | అమలు |
| --- | --- | --- |
| YouTube ([Developer Policies guide](https://developers.google.com/youtube/terms/developer-policies-guide)) | User అడిగినా, authorization verify కాకపోయినా డేటా 30 రోజుల్లో delete; login credentials store చేయకూడదు; quota కోసం అనేక Cloud projects వాడకూడదు; 10,000 units దాటాలంటే API Compliance Audit | Revoke webhook → purge job; ఒకే project; audit కు ముందే privacy policy, screenshots సిద్ధం |
| Meta ([Platform Terms](https://developers.facebook.com/terms), [deletion callback](https://developers.facebook.com/docs/development/create-an-app/app-dashboard/data-deletion-callback)) | User అడిగితే వెంటనే deletion; privacy policy లో deletion సూచనలు; Platform Data ను చెప్పిన purpose కే వాడాలి; service providers తో written agreement; Meta reviews/assessments కు సహకారం | `/webhooks/meta/data-deletion` endpoint + confirmation code; vendor DPA register |

### 16.5 Copyright, consent, policy packs

- **Stock, music:** license ఉన్న libraries మాత్రమే; `asset_licenses` (source, license\_type, proof\_url, expiry) row లేని asset render కు వెళ్ళదు.
- **AI-generated assets:** పూర్తిగా AI చేసిన output పై copyright ownership చట్టపరంగా ఇంకా స్పష్టం కాదు (అంచనా); అందుకే human edits, prompts, provider commercial-use terms ను record చేస్తాము.
- **Competitor content:** patterns విశ్లేషణ మాత్రమే; text, video, thumbnail copy చేయము.
- **Consent records:** `consent_records` (person, type: voice/likeness, scope, signed\_doc\_url, expires\_at, revoked\_at). Row లేకపోతే A06/A07 workflow block; revoke అయితే voice model delete.
- **Policy packs (A16):** versioned JSON rules. Healthcare: cure guarantee, before/after claims నిషేధం; finance: assured returns నిషేధం, risk disclosure; education: ఆధారం లేని "100% placement" నిషేధం. Pack లోని ప్రతి rule ను lawyer ఆమోదించాలి.

### 16.6 Backup మరియు DR (ప్రతిపాదన)

| Data | Backup | RPO | RTO |
| --- | --- | --- | --- |
| PostgreSQL (Temporal state సహా) | Point-in-time recovery + daily snapshot వేరే region లో | 15 నిమిషాలు | 4 గంటలు |
| R2 media | Object versioning; final renders తిరిగి తయారు చేయవచ్చు | 24 గంటలు | 8 గంటలు |
| Redis | Cache మాత్రమే, rebuild | — | 1 గంట |

ప్రతి quarter ఒక restore drill; ఫలితం `audit_logs` లో నమోదు.

### 16.7 Data retention మరియు offboarding (ప్రతిపాదన)

| Data | Retention |
| --- | --- |
| OAuth tokens | Disconnect అయిన వెంటనే delete |
| Platform API data (analytics) | 30 రోజులకు refresh; revoke తర్వాత 30 రోజుల్లో delete |
| Intermediate renders | 90 రోజులు |
| `audit_logs` | కనీసం 1 సంవత్సరం |
| Consent records | Consent కాలం + 3 సంవత్సరాలు |

Offboarding: రోజు 0 న tokens revoke + export ZIP అందుబాటు → రోజు 30 న hard delete → రోజు 60 నాటికి backups నుండి తొలగింపు → deletion confirmation email.

### 16.8 Certifications

SOC 2 Type II కు 6–12 నెలలు, సుమారు Rs15–40 lakh (అంచనా); ISO 27001 కు 4–9 నెలలు, సుమారు Rs8–20 lakh (అంచనా). Enterprise customers అడిగినప్పుడే మొదలుపెట్టాలి. అప్పటివరకు: public security page, DPA template, సంవత్సరానికి ఒక pen test.

## 17. Quality control, testing, DevOps, monitoring

**ప్రతి content piece publish కావడానికి ముందు 13 automated checks దాటాలి; ప్రతి code లేదా prompt మార్పు tests దాటాలి; ఏదైనా తప్పు జరిగితే ఒక్క click తో publishing మొత్తం ఆపే kill switch ఉండాలి.**

### Part A: Content quality control (A17, A14, A15, A16 తో కలిసి)

A17 Quality Control ప్రతి asset కి ఒక `qc_report` (JSON) తయారు చేస్తుంది. ఏ ఒక్క "blocker" check fail అయినా ఆ item approval queue కి వెళ్ళదు. కింద ఉన్న thresholds అన్నీ ప్రతిపాదిత విలువలు (అంచనా); pilot తర్వాత సవరించాలి.

| # | Check | Automatic గా ఎలా | Pass threshold | Fail అయితే |
| --- | --- | --- | --- | --- |
| 1 | Grammar | LLM proofreading pass (Telugu, Hindi, English); English కి LanguageTool అదనం | 0 high-severity errors | Auto-fix, తర్వాత re-check; 2 సార్లు fail అయితే A05 కి |
| 2 | Spelling | Brand glossary + dictionary; on-screen Telugu text ని source text తో exact match | Brand/doctor/place names 100% సరిగ్గా | Auto-fix; పేర్లలో తప్పు ఉంటే human |
| 3 | Brand consistency | A14: colour, font, logo placement rules; tone ని LLM rubric తో score | Rubric 4/5 పైన; banned words 0 | A05 లేదా A08 కి తిరిగి |
| 4 | Video quality | `ffprobe` (resolution, fps, bitrate, codec); FFmpeg `blackdetect`, `freezedetect` | 1080p కనీసం, H.264/AAC; black frame 0.5s మించకూడదు | Re-encode auto; మళ్ళీ fail అయితే A06 కి |
| 5 | Audio quality | FFmpeg `ebur128`/`loudnorm`, `silencedetect`, clipping check | సుమారు -14 LUFS (±1), true peak -1 dBTP లోపు; 1.5s మించిన silence లేదు | `loudnorm` తో auto-fix; voice లోపం అయితే A07 కి |
| 6 | Subtitle sync | Final audio పై forced alignment (Telugu కి Sarvam Saaras) vs SRT timestamps | Drift 200ms లోపు; ఒక line లో 42 chars లోపు | Auto re-time; ఇంకా fail అయితే A19 కి |
| 7 | Aspect ratio | `ffprobe` width/height vs platform profile; safe-zone overlay check | Reels/Shorts 9:16, YouTube 16:9, feed 1:1 లేదా 4:5 | A10 auto re-render |
| 8 | Originality | pgvector embedding similarity: brand పాత posts తో, A03 సేకరించిన competitor content తో | Own content 0.90 లోపు; competitor 0.80 లోపు | A05 కి rewrite; competitor match అయితే human |
| 9 | Copyright permissions | ప్రతి asset కి `asset_licences` row (source, licence type, proof URL, expiry) ఉందా | 100% assets కి licence; voice clone కి consent record | Blocker: asset మార్చాలి; auto-fix లేదు |
| 10 | Platform policies | A16 rules engine: AI label (`containsSyntheticMedia`), IT Rules labelling, banned claims, hashtag/length limits | 0 violations | Sensitive topic అయితే ఎప్పుడూ human; ఇతరత్రా producing agent కి |
| 11 | Metadata quality | A09: title/description length, keyword ఉందా, language tag, thumbnail ఉందా | Platform limits లోపు; clickbait rubric pass | Auto-fix |
| 12 | Links | HTTP HEAD/GET, redirect chain, UTM parameters, HTTPS | 200 status; 2 redirects లోపు | Retry; ఇంకా fail అయితే human (link తప్పు కావచ్చు) |
| 13 | CTA accuracy | CTA లోని phone, WhatsApp, address ని tenant `brand_profile` తో exact match | 100% match | Blocker: human |

A15 Fact-Check ప్రతి factual claim కి source URL అడుగుతుంది; source లేని claim తొలగించబడుతుంది లేదా human కి వెళ్తుంది. ఉదాహరణ: "Hyderabad లో 70% patients Google లో doctor ని వెతుకుతారు" అనే వాక్యానికి source లేకపోతే publish కాదు.

### Part B: Software quality

| Test రకం | ఏమి పరీక్షిస్తుంది | Tool | ఎప్పుడు |
| --- | --- | --- | --- |
| Unit tests | Pure logic: scheduling, quota లెక్క, QC rules | pytest, Vitest | ప్రతి commit |
| Contract tests | Provider మరియు platform adapters; recorded responses (mocks) + sandbox/test accounts | pytest + VCR-style cassettes | ప్రతి PR; live sandbox రోజుకు ఒకసారి |
| Workflow replay | పాత Temporal histories కొత్త code తో replay; non-determinism దొరుకుతుంది | Temporal Replayer | Workflow code మారిన ప్రతిసారి |
| LLM golden set | 30-50 briefs (doctors/Hyderabad, Telugu, sensitive topics), scored rubrics | Langfuse datasets + LLM judge + నెలవారీ human sample | ప్రతి prompt లేదా model మార్పు |
| End-to-end | Brief నుంచి approval, schedule వరకు UI flow | Playwright | Staging deploy తర్వాత |
| Load tests | 100 videos ఒకేసారి render: queue time, worker memory | k6 + synthetic jobs | Release ముందు |

Golden set నియమం: సగటు rubric score గత baseline కంటే తగ్గితే ఆ prompt merge కాదు. Platform sandbox పరిమితి: YouTube కి నిజమైన sandbox లేదు, కాబట్టి ప్రత్యేక test channel కి `private` videos upload చేయాలి; Meta కి test app మరియు test users వాడాలి.

**CI/CD (GitHub Actions):**

1. Lint + type check (ruff, mypy, eslint, tsc)
2. Unit, contract, replay tests
3. Docker images build, vulnerability scan, secrets scan
4. Staging కి deploy; Alembic migrations (backward-compatible మాత్రమే: ముందు column add, తర్వాతి release లో drop)
5. Playwright smoke tests
6. Production కి manual approval తో deploy; health check fail అయితే మునుపటి image tag కి auto rollback

**Environments:** `local` (Docker Compose, అన్ని providers mock), `staging` (test social accounts, చౌక models), `production`. Feature flags ని మొదట Postgres `feature_flags` table (per-tenant) తో నడపాలి; కొత్త provider లేదా agent version మొదట Teamlink సొంత tenant కి మాత్రమే on చేయాలి.

### Part C: Operations

**Observability stack (ధరలు Dec 2026):**

| అవసరం | ఎంపిక | ధర | ప్రత్యామ్నాయం |
| --- | --- | --- | --- |
| Traces, metrics, logs | OpenTelemetry SDK → Grafana Cloud | Free tier: 10k metric series, 50 GB logs, 50 GB traces, 14 రోజుల retention; Pro $19/నెల + usage ([source](https://grafana.com/pricing/)) | Self-hosted Grafana + Prometheus + Loki + Tempo |
| Error tracking | Sentry | Developer free (1 user, 5K errors/నెల); Team $26/నెల (50K errors) ([source](https://sentry.io/pricing/)) | GlitchTip (self-host) |
| LLM tracing + evals | Langfuse | Hobby free (50k units); Core $29/నెల (100k units, తర్వాత $8/100k); self-host MIT, free ([source](https://langfuse.com/pricing)) | Arize Phoenix, LangSmith |
| Workflows | Temporal Web UI | Self-host తో ఉచితం | Temporal Cloud |

ప్రారంభ ఖర్చు సుమారు $55/నెల, అంటే Rs4,950 (Sentry Team + Langfuse Core; Grafana free). ప్రతి trace లో `tenant_id`, `campaign_id`, `workflow_id`, `agent_id` ఉండాలి; అప్పుడు A23 Cost & Budget Controller ప్రతి post ఖర్చు లెక్కించగలదు.

**SLOs (ప్రతిపాదిత లక్ష్యాలు, 30 రోజుల window):**

| SLO | Target |
| --- | --- |
| Scheduled post, నిర్ణీత సమయానికి 2 నిమిషాల లోపు publish | 99% |
| Publish success rate (retries తర్వాత) | 99.5% |
| Workflow completion (brief నుంచి approval-ready వరకు, human జోక్యం లేకుండా) | 95% |
| Render queue wait, p95 | 10 నిమిషాల లోపు |
| App/API availability | 99.5% |

**Alerts:** publish failure వరుసగా 3 సార్లు; OAuth token refresh fail; YouTube quota 80% దాటడం; render queue 30 నిమిషాలు మించడం; tenant రోజువారీ ఖర్చు budget లో 80%; platform నుంచి policy strike లేదా removal notice (వెంటనే page). Alerts ముందుగా Slack/WhatsApp, critical అయితే phone call.

**Incident runbook outline:**

1. Detect: alert ఎవరికి వెళ్ళింది, severity (SEV1: తప్పు content publish అయింది; SEV2: publishing ఆగింది; SEV3: ఆలస్యం)
2. Contain: kill switch on; SEV1 అయితే post ని platform API ద్వారా delete లేదా private చేయడం
3. Diagnose: Temporal history, Langfuse trace, Sentry error
4. Fix + verify: staging లో replay, తర్వాత production
5. Communicate: ప్రభావిత tenants కి 1 గంటలో సమాచారం
6. Post-mortem: 48 గంటల్లో; కొత్త test లేదా QC rule జోడించడం తప్పనిసరి

**Kill switch:** A11 Publishing & Scheduling ప్రతి publish activity కి ముందు రెండు flags చదువుతుంది. Flag on ఉంటే post `paused` status లో ఉంటుంది, పోదు; off చేసాక సమయం దాటిన posts తమంతట తాము publish కావు, human మళ్ళీ schedule నిర్ధారించాలి.

```sql
CREATE TABLE publishing_controls (
  scope        text NOT NULL CHECK (scope IN ('global','tenant','account')),
  scope_id     uuid,               -- global కి NULL
  paused       boolean NOT NULL DEFAULT false,
  reason       text,
  paused_by    uuid,
  paused_at    timestamptz,
  UNIQUE (scope, scope_id)
);
```

Global switch ని platform admin మాత్రమే, tenant switch ని ఆ tenant owner కూడా వాడగలరు. ప్రతి మార్పు `audit_log` లో నమోదు అవుతుంది.

## 18. Analytics, self-improvement, A/B testing

**Platform APIs views, engagement వరకు ఇస్తాయి కానీ business conversions ఇవ్వవు, మరియు data 1-3 రోజులు ఆలస్యంగా వస్తుంది; అందుకే మన సొంత UTM + short-link tracking కట్టాలి, ప్రతి మార్పును ఆ account సొంత baseline తో పోల్చాలి, sample చిన్నదైతే "ఇంకా ఖచ్చితంగా తెలియదు" అని నిజాయితీగా చెప్పాలి.**

### Part A — A12 Analytics, A24 Reporting

**Metric availability (Dec 2026 official docs ప్రకారం)**

| Metric | YouTube | Instagram | Facebook |
| --- | --- | --- | --- |
| Impressions | Partly: Reporting API bulk reach reports లో `video_thumbnail_impressions` (Jan 2026 నుంచి) | Not available: `impressions` తీసేశారు, బదులు `views` | Not available: Nov 2025 లో తీసేశారు, బదులు `post_media_view` |
| Views | Available: `views`, `engagedViews` | Available: `views` | Available: `post_media_view`, `post_video_views` |
| Reach | Not available (unique viewers Studio లో మాత్రమే, నా అవగాహన) | Available: `reach` (estimated) | Partly: `post_total_media_view_unique`; పాత reach metrics June 2026 లో తీసేశారు |
| Watch time | Available: `estimatedMinutesWatched` | Partly: Reels కి మాత్రమే `ig_reels_video_view_total_time` | Available: `post_video_view_time` |
| Avg view duration | Available: `averageViewDuration` | Partly: `ig_reels_avg_watch_time` | Available: `post_video_avg_time_watched` |
| Audience retention | Available: `audienceWatchRatio` curve | Not available (curve లేదు; `reels_skip_rate` మాత్రమే) | Available: `post_video_retention_graph` |
| Likes | Available | Available | Available: `post_reactions_by_type_total` |
| Comments | Available | Available | Available (post object నుంచి) |
| Shares | Available | Available | Available (post object నుంచి) |
| Saves | Not available (`playlistSaves` మాత్రమే) | Available: `saved` | Not available |
| Subscribers / followers | Available: `subscribersGained/Lost` | Partly: `followers_count`; per-post `follows` Reels కి లేదు | Partly: `page_follows`; `page_fans` తీసేశారు |
| Click-through rate | Partly: `video_thumbnail_impressions_ctr` (bulk report) | Not available (`link_clicks` Stories కి మాత్రమే) | Partly: `post_clicks` ÷ views మనమే లెక్కిస్తాం |
| Engagement rate | మనమే లెక్కిస్తాం | మనమే (`total_interactions` ఉంది) | మనమే (`page_post_engagements` ఉంది) |
| Conversions | Not available | Not available | Not available |

Sources: [YouTube Analytics metrics](https://developers.google.com/youtube/analytics/metrics), [YouTube revision history](https://developers.google.com/youtube/reporting/revision_history), [Instagram media insights](https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/insights/), [Facebook Page insights](https://developers.facebook.com/docs/graph-api/reference/v26.0/insights), [Page Insights deprecations](https://developers.facebook.com/blog/post/2025/08/15/page-insights-api-updates/).

**Data delay మరియు జాగ్రత్తలు**

- YouTube Analytics API: 48-72 గంటల processing delay. మొదటి రోజుల views/likes/comments కోసం YouTube Data API `videos.list` వాడాలి (1 unit per call).
- Instagram: data 48 గంటల వరకు ఆలస్యం కావచ్చు; Story metrics 24 గంటలే ఉంటాయి; carousel లోపలి ఒక్కో image కి insights లేవు.
- Facebook: చాలా metrics 24 గంటలకు ఒకసారి update; 100 కంటే తక్కువ likes ఉన్న Page కి insights రావు; ఒక query లో 90 రోజులే.
- Meta ప్రతి కొన్ని నెలలకు metrics తీసేస్తోంది. అందుకే metric names code లో కాకుండా provider adapter లోని mapping table లో ఉండాలి.

**Unified metric model**

`metric_snapshots(tenant_id, content_id, platform, captured_at, age_hours, impressions, views, reach, watch_time_sec, avg_view_sec, retention_curve jsonb, likes, comments, shares, saves, follows, clicks, raw jsonb)`. Platform ఇవ్వని metric `NULL` గా ఉంటుంది, ఎప్పుడూ `0` కాదు.

| Platform | `engagement_rate` నిర్వచనం |
| --- | --- |
| YouTube | (likes + comments + shares) ÷ `engagedViews` |
| Instagram | `total_interactions` ÷ `reach` |
| Facebook | (reactions + comments + shares + clicks) ÷ `post_total_media_view_unique` |
| Cross-platform పోలిక | `interaction_rate_per_view` = interactions ÷ views (మూడింటిలో ఒకే formula) |

**Sync cadence:** publish అయిన మొదటి 48 గంటలు ప్రతి గంటకు (Temporal schedule), తర్వాత 30 రోజులు రోజుకు ఒకసారి, ఆ తర్వాత వారానికి ఒకసారి. ప్రతి snapshot లో `age_hours` ఉంటుంది కాబట్టి "48 గంటల వయసులో" అన్ని posts ను సమానంగా పోల్చవచ్చు.

**Reports (A24)**

| Report | విషయం |
| --- | --- |
| Daily | నిన్న publish అయినవి, 24h views/engagement, failed posts, సమాధానం కావాల్సిన comments, ఖర్చు |
| Weekly | Top 3 / bottom 3 posts, baseline తో పోలిక, insight cards, experiments స్థితి, వచ్చే వారం మార్పులు |
| Monthly | Campaign objective vs actual, follower growth, leads మరియు cost per lead, pillar-wise పనితీరు, తదుపరి నెల సిఫార్సులు |
| Platform comparison | Platform వారీగా `interaction_rate_per_view`, avg view duration, clicks, leads; definitions వేరని footnote తప్పనిసరి |

**Conversion tracking:** ప్రతి post link `utm_source=instagram&utm_medium=organic&utm_campaign=<campaign_id>&utm_content=<content_id>` తో, మన short-link (`go.<tenant-domain>/x7k2`) ద్వారా వెళ్తుంది. Redirect service click ను లెక్కిస్తుంది; landing page లోని optional lead form `content_id` తో lead ను `conversions` table లో రాస్తుంది. WhatsApp click-to-chat కూడా అదే short-link ద్వారా. Instagram caption links click కావు కాబట్టి అక్కడ bio link + Stories link మాత్రమే పనిచేస్తాయి.

### Part B — A13 Self-Improvement, A21 Experiment

**Loop:** tag → measure → compare → decide → apply/approve.

1. **Tag:** ప్రతి content కి `content_features`: `hook_type` (question / statistic / story / myth-buster), `duration_bucket`, `pillar`, `format`, `language`, `posting_slot`, `thumbnail_style`, `cta_type`.
2. **Baseline:** అదే account, అదే platform, అదే format లోని చివరి 30 posts యొక్క 48h మరియు 7d median. Industry averages తో పోల్చము.
3. **Score:** post విలువ ÷ baseline median. ఉదా. 1.3 అంటే baseline కంటే 30% ఎక్కువ.
4. **Decide:** కింది sample నియమాలతో.

**చిన్న sample పై నిజాయితీ (thresholds మన అంచనా)**

| ఒక్కో variant కి posts | System ఏమి చెబుతుంది |
| --- | --- |
| 5 కంటే తక్కువ | "Data చాలదు"; ఏ నిర్ణయం లేదు |
| 5-11 | "ప్రాథమిక సూచన"; auto-apply లేదు |
| 12+, కనీసం 2 వారాలు, గెలిచే సంభావ్యత ≥ 90% | "నమ్మదగిన ఫలితం" |

Allocation కి Thompson sampling: ప్రతి variant కి "ఇది మంచిదయ్యే అవకాశం" అనే అంచనా ఉంటుంది; బాగా పనిచేస్తున్న variant కి ఎక్కువ slots, మిగతావాటికి కనీసం 20% slots ఇస్తూ నేర్చుకోవడం కొనసాగుతుంది. ఒక్క viral post ఫలితాన్ని వక్రీకరించకుండా median వాడతాం.

**Platform A/B API లేనప్పుడు experiment design**

- ఒకసారి ఒకే variable మారుతుంది; మిగతా features స్థిరం.
- Alternating schedule: A, B వారంలోని రోజులను మార్చుకుంటూ (వారం 1: Mon-A, Wed-B; వారం 2: Mon-B, Wed-A).
- Matched pairs: ఒకే pillar, ఒకే duration, ఒకే slot ఉన్న జతలను 2-4 వారాలు పోల్చడం.
- YouTube native [A/B test titles & thumbnails](https://support.google.com/youtube/answer/16391400) (3 options వరకు, watch time share ఆధారం, 2 వారాల వరకు) Studio లో manual గా మాత్రమే; A20 మూడు thumbnails తయారు చేసి, user కి upload checklist ఇస్తుంది, ఫలితాన్ని user నమోదు చేస్తారు.

**ఏది auto, ఏది approval**

| Auto-apply (brand rules లోపల, audit log తో, undo ఉంటుంది) | Approval తప్పనిసరి |
| --- | --- |
| Posting time slot | Brand voice, tone, logo, colours, tagline |
| Hashtag sets | కొత్త content pillar లేదా pillar తొలగింపు |
| Hook style (approved list లోనిది) | Language mix, target audience మార్పు |
| Duration bucket, CTA placement | Avatar / voice మార్పు, sensitive topics, budget పెంపు |

**ఉదాహరణ weekly insight card (సంఖ్యలు illustrative, నిజమైన data కాదు)**

```json
{
  "insight": "Question hook Reels vs statistic hook Reels",
  "platform": "instagram",
  "sample": {"question": 9, "statistic": 8},
  "metric": "avg_watch_time_48h",
  "baseline_median_sec": 11.0,
  "question_median_sec": 14.2,
  "statistic_median_sec": 10.6,
  "probability_question_better": 0.86,
  "confidence_label": "ప్రాథమిక సూచన",
  "action": "వచ్చే వారం question hooks వాటా 50% నుంచి 65% కి (auto, brand rules లోపల)",
  "caveat": "Sample చిన్నది; 12 posts చేరాక మళ్లీ పరిశీలన. Growth కు హామీ కాదు."
}
```

ప్రతి insight card లో sample size, confidence label, caveat తప్పనిసరి; "viral అవుతుంది" లేదా "growth ఖాయం" వంటి వాక్యాలను A17 Quality Control block చేస్తుంది.

## 19. Cost model మరియు unit economics

**Economy tier లో ఒక brand యొక్క 30-day campaign కు AI ఖర్చు సుమారు Rs4,340 మాత్రమే; లాభాన్ని నిర్ణయించేది avatar/AI video seconds (Rs4.5/sec), కాబట్టి వాటిని credits గా అమ్మి A23 Cost & Budget Controller తో hard cap పెట్టాలి.**

### 19.1 Unit prices (Rs90 = $1)

| Item | లెక్క | Rs |
| --- | --- | --- |
| LLM input (Claude Sonnet 5.5) | $2 × 90 per 1M tokens | 180 / 1M |
| LLM output | $10 × 90 per 1M tokens | 900 / 1M |
| TTS (Sarvam Bulbul v3) | Rs30 ÷ 10,000 chars | 0.003 / char |
| AI image | $0.04 × 90 | 3.6 / image |
| Photo avatar (Hedra / HeyGen) | $0.05 × 90 | 4.5 / sec |

### 19.2 ఒక content piece ఖర్చు

Token, character, image సంఖ్యలు మరియు render ఖర్చు అన్నీ (అంచనా); LLM లైన్‌లో A05, A08/A06, A09, A10, A14, A15, A16, A17, A19, A20 అన్నీ కలిపి ఉన్నాయి. Telugu voiceover సుమారు 14.5 chars/sec (అంచనా).

| Line | Image post | 6-slide carousel | 45-sec Reel/Short | 8-min video |
| --- | --- | --- | --- | --- |
| LLM tokens (in + out) | 60k + 8k | 90k + 12k | 150k + 20k | 400k + 60k |
| LLM Rs | 10.8 + 7.2 = 18 | 16.2 + 10.8 = 27 | 27 + 18 = 45 | 72 + 54 = 126 |
| TTS | 0 | 0 | 650 chars × 0.003 = 2 | 7,000 × 0.003 = 21 |
| Images (retries తో) | 3 × 3.6 = 10.8 | 8 × 3.6 = 28.8 | 10 × 3.6 = 36 | 43 × 3.6 = 154.8 |
| Render + subtitles + QC frames | 0.5 | 1 | 4 | 30 |
| **Economy మొత్తం** | **Rs29** | **Rs57** | **Rs87** | **Rs332** |
| Avatar seconds (25%) | 0 | 0 | 11.25 × 4.5 = 51 | 120 × 4.5 = 540 |
| **Standard మొత్తం** | **Rs29** | **Rs57** | **Rs138** | **Rs872** |

ఒక Reel ను YouTube Shorts, Instagram, Facebook మూడింటికీ publish చేయడం వల్ల అదనపు ఖర్చు దాదాపు సున్నా: API calls ఉచితం, A10 captions ఖర్చు పై LLM లైన్‌లో ఉంది.

### 19.3 ఉదాహరణ 30-day campaign (డాక్టర్ల కోసం digital marketing, Hyderabad)

| Line | Economy | Standard |
| --- | --- | --- |
| 12 Reels | 12 × 87 = 1,044 | 12 × 138 = 1,656 |
| 6 image posts + 6 carousels | 174 + 342 = 516 | 516 |
| 4 long videos | 4 × 332 = 1,328 | 4 × 872 = 3,488 |
| Content subtotal | 2,888 | 5,660 |
| Rejection/regeneration buffer 25% (అంచనా) | 722 | 1,415 |
| A02 + A03 + A04 + A18: 1.5M in + 150k out = 270 + 135, search tools 100 (అంచనా) | 505 | 505 |
| A12 + A13 + A24: 4 weekly runs × (200k in + 20k out = Rs54) | 216 | 216 |
| **మొత్తం** | **Rs4,331 ≈ Rs4,340 ($48)** | **Rs7,796 ≈ Rs7,800 ($87)** |

### 19.4 Platform fixed monthly cost

Verify చేసిన ధరలు: [Hetzner June 2026 లో cloud ధరలు బాగా పెంచింది](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/), 8 vCPU / 32 GB CCX33 ఇప్పుడు [$162.99/నెల](https://spendark.com/instances/ccx33/) = Rs14,670; [Cloudflare R2](https://developers.cloudflare.com/r2/pricing/) $0.015/GB-month, egress ఉచితం; [Temporal Cloud](https://docs.temporal.io/cloud/pricing) pay-as-you-go $50 per 1M Actions, minimum fee లేదు. మిగతావి (అంచనా).

| Item | MVP (1-5 brands) | 50 tenants | 500 tenants |
| --- | --- | --- | --- |
| Compute VMs (app + render workers) | 1 × 14,670 | 3 × 14,670 = 44,010 | 8 × 14,670 = 117,360 |
| PostgreSQL + Redis (అంచనా) | VM లోనే, 0 | 13,500 + 2,700 = 16,200 | 54,000 + 9,000 = 63,000 |
| Temporal Cloud Actions | 0.2M × $50 = 900 | 2M × $50 = 9,000 | 20M × $50 = 90,000 |
| R2 storage + CDN | 100 GB × $0.015 = 135 | 1,500 GB = 2,025 | 15,000 GB = 20,250 |
| Monitoring (అంచనా) | 2,000 | 8,000 | 30,000 |
| Email, backups, domain (అంచనా) | 3,000 | 3,000 | 10,000 |
| **మొత్తం / నెల** | **≈ Rs20,700** | **≈ Rs82,200** | **≈ Rs3,30,600** |
| ఒక tenant కు | — | Rs1,645 | Rs661 |

500 tenants వద్ద Temporal ను self-host చేస్తే Rs90,000 లైన్ తగ్గుతుంది, కానీ operations భారం పెరుగుతుంది.

### 19.5 Pricing ladder (INR, ఒక brand కు నెలకు)

| Plan | ధర | Included volume | Variable cost లెక్క | Gross margin (50 tenants) | (500 tenants) |
| --- | --- | --- | --- | --- | --- |
| Starter | Rs5,999 | 8 Reels + 12 posts, economy మాత్రమే | (696 + 516) × 1.25 + 721 = 2,236; gateway 2% = 120 | (5,999 − 2,236 − 120 − 1,645) ÷ 5,999 = 33% | 50% |
| Growth | Rs12,999 | 12 Reels + 12 posts + 4 long videos, 300 avatar-seconds | 4,340 + 300 × 4.5 = 5,690; gateway 260 | (12,999 − 5,690 − 260 − 1,645) ÷ 12,999 = 42% | 49% |
| Agency | Rs24,999 | 20 Reels + 20 posts + 8 long videos, 1,500 avatar-seconds | (1,740 + 860 + 2,656) × 1.25 + 721 + 6,750 = 14,041; gateway 500 | (24,999 − 14,041 − 500 − 1,645) ÷ 24,999 = 35% | 39% |

**AI video ఎక్కడ నష్టం తెస్తుంది:** Growth customer తన 4 long videos, 12 Reels ను పూర్తిగా avatar తో అడిగితే: (1,920 + 540) sec × 4.5 × 1.25 = Rs13,838. మొత్తం cost = 4,340 + 13,838 + 260 + 1,645 = Rs20,083, అంటే Rs12,999 plan పై నెలకు Rs7,084 నష్టం. Veo 3.1 Lite generative clips లో discard అయ్యే takes వల్ల effective ఖర్చు ఇంకా ఎక్కువ (అంచనా).

**Guardrail:**

- 1 credit = Rs1 provider cost; ప్రతి plan లో credits స్థిరం.
- Workflow మొదలయ్యే ముందు A23 estimate చూపిస్తుంది; 80% వద్ద alert, 100% వద్ద hard stop లేదా economy template కు fallback.
- Top-up packs cost × 1.6 కు: 100 avatar-seconds = 450 × 1.6 = Rs720.
- "Unlimited video" plan ఎప్పుడూ ఇవ్వకూడదు.

### 19.6 Build cost: మూడు మార్గాలు

| Route | నెలవారీ ఖర్చు | MVP timeline | MVP వరకు ఖర్చు |
| --- | --- | --- | --- |
| A. Founder + AI coding assistant + part-time developer | AI tools 18,000 + developer 50,000 + hosting 21,000 + API testing 10,000 ≈ Rs1.0 lakh (అంచనా) | 6 నెలలు | ≈ Rs6 lakh |
| B. 3-person team | (12L + 16L + 6L) ÷ 12 = 2.83 lakh; +15% overhead = 3.26 lakh; + infra 0.4 = Rs3.66 lakh | 4 నెలలు | 4 × 3.66 = Rs14.6 lakh |
| C. Agency outsourcing | Fixed bid | 5-6 నెలలు | Rs25-40 lakh |

- Salary ఆధారం: full-stack developer సగటు base pay [Rs10 lakh, range Rs5-17.8 lakh (Glassdoor)](https://www.glassdoor.co.in/Salaries/fulll-stack-developer-salary-SRCH_KO0,21.htm); Hyderabad mid-career సగటు [Rs13.1 lakh (PayScale)](https://www.payscale.com/research/IN/Job=Full_Stack_Software_Developer/Salary/a31a3507/Mid-Career-Hyderabad). Backend/AI Rs16 lakh, designer-QA Rs6 lakh (అంచనా).
- Agency ఆధారం: India లో SaaS MVP Rs8-25 lakh, AI-powered MVP [Rs15-40 lakh, 14-24 వారాలు](https://www.brainguru.in/?p=20180). Multi-agent + video + మూడు platform APIs ఉన్నందున ఈ product range పై భాగంలో ఉంటుంది (అంచనా).

### 19.7 12-month budget మరియు break-even

Break-even ను Growth plan contribution తో లెక్కించాం: 12,999 − 5,690 − 260 = Rs7,049 per customer.

| Scenario | 12-month budget లెక్క | Launch తర్వాత నెలవారీ fixed | Break-even customers |
| --- | --- | --- | --- |
| Lean (Route A) | 6 × 1.0 + 6 × 1.25 + one-time 1 = **Rs14.5 lakh** | Rs1.25 lakh | 1,25,000 ÷ 7,049 = **18** |
| Balanced (Route B) | 4 × 3.66 + 8 × 4.46 + 1 = **Rs51.3 lakh** | Rs4.46 lakh | 4,46,000 ÷ 7,049 = **64** |
| Outsourced (Route C) | 32.5 + 6 × 2.4 + 1 = **Rs47.9 lakh** | Rs2.4 lakh | 2,40,000 ÷ 7,049 = **35** (build ఖర్చు 24 నెలల్లో తిరిగి రావాలంటే 54) |

One-time Rs1 lakh = legal, app review, security checks (అంచనా). నెలవారీ fixed లో team, hosting, marketing ఉన్నాయి (అంచనా).

### 19.8 Plan అత్యంత sensitive గా ఉన్న మూడు సంఖ్యలు

1. **ఒక customer వాడే avatar/AI video seconds.** Rs4.5/sec; 25% నుంచి 100% కు వెళ్తే Growth plan లాభం నుంచి Rs7,084 నష్టానికి మారుతుంది.
2. **Rejection/regeneration rate.** 25% అనుకున్నాం; 60% అయితే economy campaign 2,888 × 1.6 + 721 = Rs5,342 అవుతుంది, margin సుమారు 8 points తగ్గుతుంది.
3. **Realized price (ARPU).** Market Rs7,999 మాత్రమే చెల్లిస్తే contribution 7,999 − 5,690 − 160 = Rs2,149; Lean break-even 18 నుంచి 59 customers కు పెరుగుతుంది.

## 20. Roadmap – MVP నుంచి V2 వరకు

**24 agents, 37 modules, visual workflow builder అన్నీ ఒకేసారి కట్టకూడదు: ముందు 3 వారాల concierge validation, తర్వాత 14 agents తో ఒకే fixed workflow ఉన్న MVP, paying customers వచ్చాకే V1 మరియు V2 – మరియు Meta / Google verification లను మొదటి రోజే మొదలుపెట్టాలి, ఎందుకంటే schedule ని నిర్ణయించేది code కాదు, అవే.**

### Phases

| Phase | Duration | Scope | Agents live | Platforms | Exit gate (proposed) |
| --- | --- | --- | --- | --- | --- |
| **Phase 0 – Validation** | 2-3 వారాలు | Teamlink brand + 1-2 friendly clients కి 2-3 campaigns "concierge" పద్ధతిలో: scripts, prompts, manual editing, manual posting. Product UI లేదు. Verifications మొదలు | ఏదీ లేదు (prompts + scripts మాత్రమే) | YouTube, Instagram, Facebook – చేతితో post | కనీసం 60 posts publish; client edit లేకుండా approve చేసినవి ≥ 70%; కనీసం 1 client నెలకు డబ్బు కట్టడానికి రాతపూర్వకంగా ఒప్పుకోవాలి; ఒక post కి అసలు cost కొలవాలి |
| **MVP** | 10-12 వారాలు target; వాస్తవికంగా 14-18 వారాలు (అంచనా) | Single organisation, brand kit, campaign wizard, ఒక fixed Temporal workflow, image posts + carousels + 30-60 sec Reels/Shorts, Telugu + English, manual approval, publishing, basic analytics | A01, A04, A05, A06, A07, A08, A09, A10, A11, A12, A14, A16, A17, A23 | YouTube, Instagram, Facebook | 3 brands కి 30-day campaign పూర్తిగా product ద్వారా; publish success ≥ 97%; brief నుంచి approval-ready calendar ≤ 24 గంటలు; ఒక Reel cost ≤ Rs150 (అంచనా target); Meta Advanced Access + YouTube audit approved |
| **V1** | 12-16 వారాలు (అంచనా) | Multi-tenant SaaS (row-level security), billing, roles, A02/A03 research, long-form video, A13 self-improvement, A24 reports, cost controls, auto-approve tier | MVP + A02, A03, A13, A15, A18, A19, A20, A24 | అదే 3 + Google Business Profile | 10 paying tenants; monthly churn ≤ 10%; tenant isolation test లో 0 leaks; gross margin ≥ 60% |
| **V2** | 16+ వారాలు (అంచనా) | Visual workflow builder, social inbox, A/B experiments, మరిన్ని platforms, agency white-label | అన్ని 24 (A21, A22 చేరతాయి) | + LinkedIn, X, Pinterest, Threads | 3 agency (white-label) customers; 50 paying tenants; support tickets ≤ 2 per tenant per month |

MVP లో A15 (Fact-Check) లేదు కాబట్టి health, finance, legal వంటి sensitive topics అన్నీ manual approval లోనే ఉంటాయి – ఇది shared approval tiers కి అనుగుణమే.

### Verification lead times (critical path)

| Item | Official మాట | వాస్తవంగా plan చేయాల్సింది |
| --- | --- | --- |
| Meta Business Verification | [Meta FAQ](https://developers.facebook.com/documentation/resp-plat-initiatives/appreview/FAQs) ప్రకారం "a few days", documents నాణ్యతపై ఆధారం | 2026 లో developers [22+ business days](https://communityforums.atmeta.com/questions-and-discussions-26/business-verification-in-review-since-oct-1-2026-22-business-days-blocking-advanced-access-for-an-instagram-publishing-app-181550) ఆగినట్లు report చేశారు. 4-6 వారాలు buffer (అంచనా) |
| Meta App Review (Advanced Access) | అదే FAQ: మొత్తం process "up to several weeks" | ఒక cycle 10-20 రోజులు అని [practitioner guide](https://singhamandeep.com/meta-app-review-process/); reject అయితే మళ్లీ cycle. Business Verification పూర్తయ్యాకే submit చేయగలరు, మరియు working publish flow యొక్క screen recording కావాలి |
| Google OAuth verification | Brand 2-3 business days, sensitive scopes 10 business days ([Google FAQ](https://support.google.com/cloud/answer/13463817)); [developer docs](https://developers.google.com/identity/protocols/oauth2/production-readiness/sensitive-scope-verification) లో 3-5 business days | 2-4 వారాలు (అంచనా); demo video, privacy policy, verified domain అవసరం |
| YouTube API compliance audit | 2 Nov 2026 నుంచి audit లేని projects videos కూడా public గా upload చేయవచ్చు ([revision history](https://developers.google.com/youtube/v3/revision_history)); audit quota పెంపుకు మాత్రమే, దానికి [ప్రత్యేక form](https://support.google.com/youtube/contact/yt_api_form) | Official lead time ప్రచురించలేదు; 4-8 వారాలు (అంచనా) |

Meta app Development mode లో ఉన్నప్పుడు app role ఉన్న సొంత accounts (Teamlink Pages) కి publish చేయవచ్చు; ఇతర clients accounts కి మాత్రం Advanced Access కావాలి. అందుకే MVP pilot clients ని మొదట app testers గా చేర్చి, లేదా approval వచ్చేవరకు వారి YouTube uploads చేతితో చేయాలి.

### Team per phase

| Phase | అవసరమైన వ్యక్తులు |
| --- | --- |
| Phase 0 | Founder (brief, approvals, client conversations) + AI coding assistant + part-time video editor/designer (Telugu తెలిసినవారు) |
| MVP | పైవారు + part-time senior engineer (వారానికి 8-10 గంటలు: architecture, security, OAuth token storage review) + Telugu content reviewer |
| V1 | + 1 full-time full-stack engineer, part-time DevOps, customer support/onboarding వ్యక్తి, CA/legal సలహా (GST billing, DPDP – core obligations 14 May 2027 నుంచి) |
| V2 | + 2వ engineer, frontend/UX (workflow builder కోసం), sales/partnerships |

నిజాయితీగా: AI coding assistant తో screens, CRUD, prompts వేగంగా వస్తాయి. కానీ OAuth token refresh, Temporal retries, FFmpeg + libass/HarfBuzz Telugu rendering, upload failures వంటి integration పనులు నెమ్మదిగా సాగుతాయి, మరియు senior engineer review లేకుండా tenant data మరియు social tokens ఉన్న system ని production లో పెట్టడం ప్రమాదం.

### Schedule పై top 6 dependencies మరియు risks

1. **Meta Business Verification + App Review** – ఆలస్యం అయితే client accounts కి publishing ఆగుతుంది. Mitigation: Day 1 submit; Development mode తో సొంత accounts పై కొనసాగడం.
2. **YouTube quota + Google OAuth** – Testing mode లో refresh tokens 7 రోజుల్లో చనిపోతాయి; రోజుకు 100 uploads దాటాలంటే audit కావాలి. Mitigation: Week 1 లో privacy policy, domain, OAuth verification; quota అవసరం కనిపించినప్పుడు audit form.
3. **Telugu quality** – voice (Sarvam Bulbul), subtitles (Saaras), Noto Sans Telugu compositing. Phase 0 లోనే native reviewer తో పరీక్షించాలి.
4. **Scope creep** – 24 agents / 37 modules ఒత్తిడి. నియమం: exit gate దాటకుండా తర్వాతి phase పని మొదలవదు.
5. **Provider మార్పులు** – Sora 2 లాగా model shutdown, ధరల మార్పు. Provider-adapter architecture + ప్రతి capability కి 2వ provider.
6. **Policy risk** – YouTube "inauthentic content" నియమం, IT Rules AI-labelling. A16 + `containsSyntheticMedia` flag MVP లోనే; templated bulk content నివారించాలి.

### మొదటి 30 రోజులు

| Week | పని | Output |
| --- | --- | --- |
| Week 1 | Meta Business Verification submit; Meta developer app, Google Cloud project సృష్టి; privacy policy + terms pages; provider accounts; 2 pilot clients ఖరారు; Teamlink brand kit | Verifications "in review"; 3 briefs సిద్ధం |
| Week 2 | Scripts తో Teamlink 30-day calendar; మొదటి 10 posts (5 image, 3 carousel, 2 Reels) Telugu + English; చేతితో publish; cost మరియు సమయం log | Live posts; cost-per-post sheet |
| Week 3 | 2 client campaigns concierge గా; approval feedback నమోదు; pricing సంభాషణ; Google brand verification submit | Edit-rate data; willingness-to-pay సమాధానం |
| Week 4 | Phase 0 gate review (go / no-go); MVP repo, Docker, PostgreSQL schema, Temporal "hello workflow"; brand kit + campaign wizard మొదటి screens | Gate నిర్ణయం; MVP skeleton |

### పని మొదలుకాక ముందు founder నిర్ణయించాల్సినవి / ఇవ్వాల్సినవి

- **Legal entity వివరాలు**: Teamlink Consultants OPC Pvt. Ltd. Certificate of Incorporation, GST certificate, PAN, address proof, company domain email, website – Meta మరియు Google verification కి.
- **Brand assets**: logo (SVG/PNG), colours, fonts, tone of voice, 10 నచ్చిన sample posts, వాడకూడని పదాలు.
- **Test social accounts**: Facebook Page, దానికి link అయిన Instagram Business/Creator account, YouTube channel – సొంతవి, test కోసం వేరేవి.
- **Provider accounts** (company card తో): Anthropic, Sarvam, image provider (GPT Image లేదా Flux), ఒక avatar provider (Hedra లేదా HeyGen), Cloudflare R2, hosting.
- **Budget**: Phase 0 + MVP కి నెలవారీ పరిమితి (API ఖర్చు, part-time engineer, editor) – A23 hard cap ఈ సంఖ్య నుంచే వస్తుంది.
- **Pilot clients**: 1-2 పేర్లు, వారి రాతపూర్వక అనుమతి, approval ఇచ్చే వ్యక్తి; doctors వంటి health clients అయితే ప్రతి post manual approval అని ముందే చెప్పాలి.
- **నిర్ణయాలు**: MVP లో avatar/voice ఎవరిది (voice cloning కి రాతపూర్వక consent), pricing పరికల్పన (per brand per month), మరియు "MVP లో లేనివి" జాబితా పై సంతకం.

## 21. Risks, తేలని విషయాలు, మీ నిర్ణయాలు

**అతి పెద్ద risks టెక్నాలజీలో లేవు: scope (అంతా ఒకేసారి నిర్మించడం), platform approvals ఆలస్యం, AI video ఖర్చు.**

### ప్రధాన risks

| Risk | ఎందుకు | తగ్గించే మార్గం |
| --- | --- | --- |
| Scope చాలా పెద్దది | 24 agents + 37 modules + builder ఒకేసారి అంటే మొదటి customer కి ముందే నెలలు, లక్షలు ఖర్చు | సెక్షన్ 20 దశలు; ప్రతి దశకు exit gate |
| Meta approvals ఆలస్యం | Business Verification కి 22+ పని దినాలు పట్టిన reports ఉన్నాయి; App Review దాని తర్వాతే | మొదటి వారంలో దరఖాస్తు; అప్పటివరకు సొంత accounts తో development mode |
| Platform policy | YouTube "inauthentic content" నియమం; Instagram లో label లేని realistic AI content కి 2 Dec 2026 నుంచి recommendations తగ్గుతాయి | మానవ approval, ప్రతి piece లో వైవిధ్యం, AI label flags ను A11 ఎప్పుడూ set చేయడం |
| AI video ఖర్చు | Growth plan లో పూర్తి avatar వాడితే నెలకు సుమారు ₹7,084 నష్టం | Credits, A23 hard caps, ఖర్చు ముందే చూపడం |
| Regulated రంగాలు | డాక్టర్ల ప్రకటనలపై NMC 6 Oct 2026 మార్గదర్శకాలు (testimonials, before-after, "Best Doctor" నిషిద్ధం). వివరాలు వార్తా కథనాల నుంచి, మూల PDF చూడలేదు | A16 policy packs; ఈ రంగాల content ఎప్పుడూ manual approval; న్యాయ సలహా |
| Music licence | Epidemic Sound API plan క్లయింట్ల campaigns చేసే agencies ని మినహాయిస్తుంది; ElevenLabs Music resale స్పష్టంగా లేదు | Custom licence అడగడం, లేదా MVP లో music లేకుండా / సొంత library |
| Remotion licence | 3 మందికి మించిన సంస్థకు నెలకు కనీసం $100 | Budget లో చేర్చడం; Shotstack fallback |
| తెలుగు నాణ్యత | Forced alignment, TTS ఉచ్చారణ తెలుగులో ఎవరూ benchmark చేయలేదు | Phase 0 లో సొంత పరీక్ష |
| Provider మార్పులు | OpenAI TTS models 6 Jan 2027 న, whisper-1 26 Feb 2027 న retire అవుతాయి | Adapter layer; వాటిపై నిర్మించకూడదు |
| చట్టం | DPDP ప్రధాన బాధ్యతల తేదీ (13 లేదా 14 May 2027, మూలాల్లో తేడా), IT Rules AI labelling | Launch కి ముందు lawyer సమీక్ష |

### సెక్షన్ల మధ్య తేడాలు – ఏది ప్రామాణికం

20 agents విడివిడిగా రాసినందున కొన్ని చోట్ల అంకెలు, పేర్లు వేరుగా వచ్చాయి. కోడ్ మొదలుపెట్టే ముందు వీటిని ఇలా తీసుకోండి:

- **Pricing:** సెక్షన్ 1 లోని ladder (₹2,999 నుంచి) మార్కెట్ ధరల ఆధారిత మొదటి ప్రతిపాదన. ఖర్చు లెక్కలతో వచ్చిన సెక్షన్ 19 ladder (₹5,999 / ₹12,999 / ₹24,999) ప్రామాణికం.
- **MVP లో agents:** సెక్షన్ 1 లో 19, సెక్షన్ 20 లో 14. సెక్షన్ 20 ప్రామాణికం.
- **ఒక Reel ఖర్చు:** సెక్షన్ 11 (₹35 / ₹89 / ₹176) production మాత్రమే; సెక్షన్ 19 (₹87 / ₹138) అన్ని agent runs తో కలిపి. Pricing కి సెక్షన్ 19 వాడండి.
- **Table పేర్లు:** సెక్షన్ 14, 15 ప్రామాణికం. ఇతర సెక్షన్లలో `audit_log`, `agent_registry`, `workflow_runs`, `metric_snapshots`, `usage_events`, `tenant_provider_keys` అని ఉన్నచోట వరుసగా `audit_logs`, `ai_agents`, `workflow_executions`, `analytics_snapshots`, `api_usage`, `provider_credentials` అని చదవాలి. ఇతర సెక్షన్లు సూచించిన కొత్త tables (`qc_report`, `asset_licences`, `feature_flags`, `publishing_controls`, `platform_capabilities`, `prompt_versions`, `model_routes`, `workflow_versions`) schema లో ఇంకా చేర్చాలి.
- **సెక్షన్ 3 రకాల లెక్క:** ప్రారంభ వాక్యంలోని LLM / code / hybrid సంఖ్యలు పట్టికతో ఒక agent తేడాగా ఉన్నాయి; పట్టికే ప్రామాణికం.
- **YouTube upload నియమం:** సెక్షన్ 20 మొదట "audit లేని projects videos private అవుతాయి" అని రాసింది. Google revision history ప్రకారం ఆ నియమం 2 Nov 2026 న తొలగింది; సెక్షన్ 20 లో సరిచేశాను. Audit quota పెంపుకు మాత్రమే అవసరం.

### ధృవీకరించనివి

- చాలా ధరలు search snippets, third-party trackers నుంచి వచ్చాయి (పోటీదారుల ధరలు, FLUX, Luma, salaries). HeyGen Avatar IV ధర దాని సొంత పేజీల్లోనే $2.31, $3.00 అని రెండు విధాలుగా ఉంది.
- Facebook Reels native scheduling, Instagram licensed music API, error codes: అధికారిక docs లో నిర్ధారించలేదు.
- QC thresholds (-14 LUFS, subtitle drift, similarity), SLOs, retention periods, exit gates: మా ప్రతిపాదనలు.
- Database SQL: భాగం 2 ను PostgreSQL 16 లో నడిపి చూశారు; భాగం 1 నడపలేదు. `uuidv7()` కి PostgreSQL 18 కావాలి.
- Meta, YouTube audit సమయాలు forum reports, అంచనాలు; అధికారిక హామీ లేదు.

### మీరు తీసుకోవాల్సిన 7 నిర్ణయాలు

1. నిర్మాణ మార్గం, budget: మీరు + AI assistant (₹6 లక్షలు), 3-person team (₹14.6 లక్షలు), agency (₹25–40 లక్షలు)?
2. మొదటి లక్ష్యం: మీ సొంత agency సాధనమా, వెంటనే SaaS గా అమ్మడమా?
3. MVP భాషలు: Telugu + English చాలా, Hindi కూడానా?
4. Phase 0 కి 2–3 pilot businesses ఎవరు?
5. Meta, Google verification కి ఏ legal entity (Teamlink OPC?), website, privacy policy?
6. MVP లో avatar / AI video ఉండాలా, లేక stock + AI images + voice తో మొదలా?
7. సెక్షన్ 19 pricing తో ఏకీభవిస్తారా?
