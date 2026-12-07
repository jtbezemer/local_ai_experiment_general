# vlam-api documentatie


> Bron: https://docs.ssc-ict.nl/vlam-api/

## Aan de slag

Welkom bij de documentatie van vlam-api. Op zoek naar de documentatie van vlam-chat? Ga naar [docs.ssc-ict.nl/vlam-chat](https://docs.ssc-ict.nl/vlam-chat).

### Wat is vlam?

vlam staat voor **Veilige Lokale AI-Modellen** en kan het beste worden gezien als AI-as-a-Service. AI-as-a-Service bij SSC-ICT betekent dat we geavanceerde AI-modellen, waaronder tekstgeneratie, transcriptie en beeldherkenning, beschikbaar stellen en hosten vanuit ons eigen GPU-cluster. Momenteel doen we dit vanuit de Koningskade, maar in de toekomst vanuit ODC Rijswijk.

### Waarom vlam?

- **AI.** Toegang tot krachtige (generatieve) AI.
- **Soeverein.** Gebouwd op open source en Europese software.
- **Veilig.** Gehost in ons overheidsdatacentrum.
- **Schaalbaar.** Geschikt voor POC's en productie.

### Wat is vlam-api?

Via vlam-api krijgen gebruikers toegang via een gestandaardiseerde API tot AI-modellen, waardoor ontwikkelaars eenvoudig AI-functionaliteiten kunnen toevoegen aan hun applicaties. Hiervan is het de intentie dat we dit Rijksbreed kunnen aanbieden.

### Wat doen we niet?

vlam ontwikkelt geen custom AI-modellen en biedt ook niet de mogelijkheid om AI-modellen te (her)trainen. Verder ontwikkelt vlam momenteel geen applicaties anders dan vlam-chat en vlam-api en is geen aanbieder van een containerplatform. We kunnen dus ook geen klant-specifieke applicaties hosten, hiervoor zal je bij SSC-ICT of je eigen IT-aanbieder moeten aankloppen.

### Volgende stappen

- Lees over de [afname-opties](afname/vast-vs-prepaid.md) (Vast vs Prepaid)
- Vraag een [proof-of-concept](afname/proof-of-concept.md) API-key aan
- Bekijk de beschikbare [modellen](modellen/index.md)


# Afname


> Bron: https://docs.ssc-ict.nl/vlam-api/afname/vast-vs-prepaid.html

### Afname-opties

De afname-opties van vlam-api werken ongeveer zoals bij een telefoonabonnement. Met een **Vast** abonnement betaal je een vast bedrag per maand en kun je onbeperkt gebruiken binnen je rate limits. Met **Prepaid** koop je vooraf budget in en betaal je naar gebruik. Het grote verschil: bij Prepaid heb je geen capaciteitsgarantie. Je kunt ook beide abonnementsvormen combineren.

#### Twee abonnementsvormen

|  | Vast | Prepaid |
|--|------|---------|
| **Betaling** | Vast bedrag per maand | Budget vooraf, afrekenen per token |
| **Gebruik** | Onbeperkt binnen rate limits | Betalen per token |
| **Capaciteit** | Gegarandeerd | Best-effort |
| **Rate limits** | Afhankelijk van abonnement | Beperkt |

##### Vast

Je kiest per model een abonnement. Je betaalt een vast bedrag per maand en kunt onbeperkt gebruiken binnen je rate limits. Hogere abonnementen geven hogere rate limits.

Zie de pagina van het betreffende [model](../modellen/index.md) voor de beschikbare abonnementen en prijzen.

##### Prepaid

Je koopt vooraf een budget in. Dit budget is een jaar geldig en kun je vrij besteden over alle modellen. Je betaalt naar verbruik per token.

Prepaid heeft beperkte rate limits en geen gegarandeerde capaciteit.

Zie de pagina van het betreffende [model](../modellen/index.md) voor de prepaid-tarieven.


> Bron: https://docs.ssc-ict.nl/vlam-api/afname/keuzehulp.html

### Keuzehulp

#### Rate limits

Bij vlam-api wordt je gebruik begrensd door **rate limits**. De belangrijkste is het aantal **concurrent requests**: hoeveel verzoeken je tegelijkertijd naar de API mag sturen. Als je deze limiet overschrijdt, ontvang je een `429 Too Many Requests` response.

Bij een **Vast** abonnement kies je zelf je niveau van concurrent requests. Hoe hoger het abonnement, hoe meer gelijktijdige verzoeken je kunt doen. Bij **Prepaid** heb je geen gegarandeerde capaciteit.

#### Welk abonnement past bij mij?

Heb je hogere rate limits nodig of gegarandeerde capaciteit?

- **Ja** → Vast
- **Nee** → Prepaid

#### Scenario's

??? example "Chatbot"

    Een organisatie draait een chatbot op `vlam-llm-medium`. Ze kiezen een **Vast** abonnement met 13 concurrent requests. Dat betekent dat 13 gebruikers tegelijkertijd een vraag kunnen stellen. Binnen deze rate limits kunnen ze onbeperkt tokens verbruiken.

??? example "Achtergrondtaak"

    Een systeem doet automatische controles in Topdesk via `vlam-llm-medium-prepaid`. Het is niet tijdkritisch — 5 minuten wachten is prima. Ze kiezen **Prepaid** en bouwen een simpele retry aan hun kant voor als er even geen capaciteit beschikbaar is.

??? example "Batch-verwerking"

    Een team doet wekelijks batch-analyses. Ze kiezen **Prepaid** en kopen budget in. Ze betalen per token en draaien de analyses 's nachts.

??? example "RAG-oplossing"

    Een organisatie heeft een RAG-oplossing. 's Nachts gebruiken ze **Prepaid** om grote hoeveelheden documenten door OCR en Embed te halen voor hun vector database. Overdag hebben ze een **Vast** abonnement voor vragen aan de RAG-oplossing, met gegarandeerde capaciteit.


> Bron: https://docs.ssc-ict.nl/vlam-api/afname/prijsbepaling.html

### Hoe we prijzen bepalen

SSC-ICT is onderdeel van de Rijksoverheid en opereert kostendekkend. Op deze pagina leggen we transparant uit hoe we tot de prijzen van vlam-api komen.

#### Stap 1 — Total Cost of Ownership per GPU

We berekenen de jaarlijkse Total Cost of Ownership (TCO) van onze GPU's. Hierin zitten alle kosten:

- **Hardware** — servers en GPU's
- **Housing** — datacenterruimte, stroom, koeling
- **Software** — besturingssysteem, containerplatform, AI-orkestratiesoftware
- **Overhead** — beheer en operationele kosten

Dit geeft ons de **TCO per GPU per jaar**.

#### Stap 2 — Kosten per model-instantie

Elk AI-model heeft een verschillend aantal GPU's nodig om te draaien. Een klein model kan toe met een kwart GPU, terwijl een groot model er 4 of 8 nodig kan hebben.

De jaarlijkse kosten van één model-instantie berekenen we als:

> **Kosten model-instantie** = (TCO per GPU × aantal GPU's) + licentiekosten model

#### Stap 3 — Prijs vast abonnement

We kijken hoeveel **concurrent requests** (gelijktijdige verzoeken) één model-instantie maximaal aankan. In de praktijk zijn dit er bijvoorbeeld 64. Dan berekenen we:

> **Prijs per concurrent request per jaar** = jaarkosten model-instantie ÷ max. aantal concurrent requests

Een afnemer die bijvoorbeeld 13 concurrent requests wil reserveren, betaalt 13 × de jaarprijs per concurrent request.

#### Stap 4 — Prijs prepaid (per miljoen tokens)

Voor prepaid gaan we uit van een serverbelasting van 30% per jaar. We berekenen hoeveel tokens één model-instantie in die tijd kan verwerken en delen de jaarkosten van de model-instantie door dat aantal:

> **Prijs per miljoen tokens** = jaarkosten model-instantie ÷ totaal aantal tokens bij 30% belasting

De verhouding tussen de prijs van input-tokens en output-tokens nemen we over van de publieke prijzen van Mistral.

!!! info "Prepaid-tarieven geldig tot 1 januari 2027"

    De prijzen per token gelden tot 1 januari 2027. Daarna volgt een prijsupdate. Het vaste abonnement valt hier niet onder.

!!! info "Waarom 30%?"
    De 30% is op dit moment een aanname. We monitoren het werkelijke gebruik van de servers (vast + prepaid) en zullen dit percentage bijstellen als het daadwerkelijke gebruik hoger blijkt te liggen. Een hoger werkelijk gebruik leidt tot een lagere prijs per token.

#### Stap 5 — Kostenverdeling

Omdat we kostendekkend opereren, vloeien alle inkomsten uit prepaid-abonnementen terug in het verlagen van de prijzen voor vaste abonnementen. Zo profiteren alle afnemers van elkaars gebruik. Aan het begin van het jaar maken we hiervoor een zo goed mogelijke inschatting op basis van het historisch verbruik.

---

#### Rekenvoorbeeld (fictief)

Onderstaand voorbeeld gebruikt een fictief model en fictieve bedragen om de berekening te illustreren. We nemen als voorbeeld **Vlam-7B**, een fictief model.

##### Uitgangspunten

| Gegeven | Waarde |
|---------|--------|
| TCO per GPU per jaar | €10.000 |
| Aantal GPU's voor het model | 2 |
| Licentiekosten model per jaar | €5.000 |
| Max. concurrent requests per instantie | 50 |
| Tokens per seconde (bij vol gebruik) | 2.000 |

##### Kosten model-instantie

> **Kosten model-instantie** = (TCO per GPU × aantal GPU's) + licentiekosten model
>
> (€10.000 × 2) + €5.000 = **€25.000 per jaar**

##### Vast abonnement

> **Prijs per concurrent request per jaar** = jaarkosten model-instantie ÷ max. aantal concurrent requests
>
> €25.000 ÷ 50 = **€500 per concurrent request per jaar**

Een afnemer die 10 concurrent requests reserveert betaalt 10 × €500 = **€5.000 per jaar**.

##### Prepaid

Bij 30% belasting draait de server 0,30 × 365 × 24 × 3.600 = ~9,5 miljoen seconden per jaar. Bij 2.000 tokens per seconde is dat ~19 miljard tokens.

> **Prijs per miljoen tokens** = jaarkosten model-instantie ÷ totaal aantal tokens bij 30% belasting
>
> €25.000 ÷ 19.000 M tokens ≈ **€1,32 per miljoen tokens**

##### Kostenverdeling

Stel dat we dat jaar €5.000 aan prepaid-inkomsten ontvangen voor dit model. Dan verlagen we de jaarkosten van de model-instantie voor het vast abonnement:

> **Verlaagde jaarkosten** = jaarkosten model-instantie − prepaid-inkomsten
>
> €25.000 − €5.000 = **€20.000 per jaar**

De prijs per concurrent request wordt dan:

> **Prijs per concurrent request per jaar** = verlaagde jaarkosten ÷ max. aantal concurrent requests
>
> €20.000 ÷ 50 = **€400 per concurrent request per jaar**


> Bron: https://docs.ssc-ict.nl/vlam-api/afname/proof-of-concept.html

### Proof-of-concept

#### Aansluitvoorwaarden

- Er zijn **geen kosten** verbonden aan de API voor een POC. We zijn er om innovatie binnen de Rijksoverheid te versnellen.
- POC keys zijn **uitsluitend bedoeld voor het ontwikkelen en testen van nieuwe applicaties door ontwikkelteams**, niet voor productie of pilots met eindgebruikers.
- Risicoprofiel van het project volgens de EU AI Act is **laag risico**.
- Vereist **positief advies** van een privacy-adviseur en security-adviseur; een e-mail is hierbij voldoende.
- Je gaat akkoord met ons **[fair-use beleid](fair-use-beleid.md)** voor POCs.
- **[Model levenscyclus](../modellen/model-levenscyclus.md) geldt niet voor POCs**: modellen kunnen op elk moment wijzigen.
De volledige aansluitvoorwaarden kan je vinden in het [aansluitvoorwaarden document](../assets/documenten/aansluitvoorwaarden-poc.pdf).

#### Wat ontvang je?

- **API-key met prepaid abonnement.** Bij deze optie heb je als afnemer geen prioriteit. Bij piekbelasting op de servers ontvangt de afnemer een HTTP 429 (Too Many Requests) response. In de praktijk komt dit zelden voor.
- **API volgt industriebrede standaarden**, waardoor integratie in bestaande systemen eenvoudig en snel verloopt.
- **6 maanden geldig**, daarna moet je een nieuwe aanvraag indienen.

#### Modellen kunnen op elk moment wijzigen

Voor POCs geldt de aankondiging en de uitfaseerfase uit [Model levenscyclus](../modellen/model-levenscyclus.md) **niet**. We werken modellen bij wanneer dat uitkomt, zonder vooraf aangekondigde periode waarin het oude model beschikbaar blijft.

Wat je wél van ons krijgt:

- We **mailen je** wanneer er iets verandert, op het adres van je aanvraag.
- Je wordt verplaatst naar een **vergelijkbaar of beter model**.

!!! tip "Gebruik de categorie"

    Werk je met een categorie zoals `vlam-llm-medium-prepaid`, dan verhuis je vanzelf mee en hoef je niets aan te passen. Zet je de modelnaam in je code, dan kan die zonder overgangsperiode verdwijnen en krijg je `400 Invalid model name`.

Voor pilots en productie ligt dit anders — daar geldt het volledige beleid. Zie [Pilot & Productie](pilot-en-productie.md).

#### Stappen voor aanvragen

1. Download het [inschrijfformulier](../assets/documenten/inschrijfformulier-poc.docx){ .md-button } en de [aansluitvoorwaarden](../assets/documenten/aansluitvoorwaarden-poc.pdf){ .md-button }
2. Vul het in en stuur het naar [sscictai@minbzk.nl](mailto:sscictai@minbzk.nl)
3. Ontvang je API-key binnen één werkweek


> Bron: https://docs.ssc-ict.nl/vlam-api/afname/pilot-en-productie.html

### Pilot & Productie

Voor pilots en productie neem je vlam-api af volgens het [modellenoverzicht](../modellen/index.md): je kiest per model een **Vast** abonnement, **Prepaid** budget of een combinatie van beide. De beschikbare abonnementen en tarieven staan op de pagina van de betreffende categorie. Zie [Vast vs Prepaid](vast-vs-prepaid.md) voor het verschil en de [Keuzehulp](keuzehulp.md) als je nog twijfelt.

Anders dan bij een proof-of-concept geldt hier de volledige [model levenscyclus](../modellen/model-levenscyclus.md): modelwissels worden aangekondigd en er is een uitfaseerperiode.

#### Aansluitvoorwaarden

- Er zijn **kosten** verbonden aan de API voor een pilot of productie-doeleinden.
- Risicoprofiel van het project volgens de EU AI Act is **laag risico**.
- Vereist: **positief advies** van een privacy-adviseur en security-adviseur. Een e-mail is hierbij voldoende.
- Je gaat akkoord met het **[fair-use beleid](fair-use-beleid.md)**. De volledige aansluitvoorwaarden kan je vinden in het [aansluitvoorwaarden document](../assets/documenten/aansluitvoorwaarden-pilot-productie.pdf).


#### Stappen voor aanvragen
1. Download het [inschrijfformulier](../assets/documenten/inschrijfformulier-pilot-productie.docx){ .md-button } en de [aansluitvoorwaarden](../assets/documenten/aansluitvoorwaarden-pilot-productie.pdf){ .md-button }
2. Vul het in en stuur het formulier naar [sscictai@minbzk.nl](mailto:sscictai@minbzk.nl)
3. Binnen één werkweek wordt een technische intake als follow-up georganiseerd om samen tot een implementatieplan te komen.


> Bron: https://docs.ssc-ict.nl/vlam-api/afname/fair-use-beleid.html

### Fair-use beleid

Het doel van vlam-api is om innovatie te stimuleren, niet blokkeren. Daarom zijn er zo min mogelijk beperkingen. Hoe handhaving werkt, verschilt per abonnementsvorm.

#### Proof-of-concept

Als afnemer van een Proof-of-Concept (POC) krijg je een Prepaid abonnement met onbeperkt budget. Er is geen tokenlimiet, maar wel een best-effort service — dus geen capaciteitsgarantie. Dit is ruimschoots genoeg voor de meeste POC's en testomgevingen.

Denk je meer nodig te hebben? **Er is altijd gesprek mogelijk om dit in overleg aan te passen.**

##### Wanneer wordt ingegrepen?

Monitoring geschiedt alleen op extreem gebruik dat de api-dienstverlening voor andere gebruikers beïnvloedt. Bijvoorbeeld bij een langdurige belasting van de server met meerdere gelijktijdige verzoeken of onredelijk veel tokens in korte tijd.

> Er wordt redelijkerwijs vanuit gegaan dat dit in de praktijk niet voor zal komen.

##### Hoe verloopt dit proces?

1. Ongewenst gebruik wordt geconstateerd;
2. Het account wordt zonder overleg beperkt. De stabiliteit van de api-dienstverlening heeft de **hoogste prioriteit**;
3. We melden bij de afnemer van de API dat er beperkingen zijn opgelegd.

!!! tip "Tips voor POC-afnemers"

    - **Gebruik je API-key alleen voor één project.** Heb je meerdere projecten? Vraag meerdere keys aan.
    - **Plan zware verwerkingen buiten kantooruren**, bijvoorbeeld als je een hele dataset wilt verwerken.
    - **Meld het als je iets groots plant.** Dan kan er rekening mee worden gehouden. Zo zit je niet ineens zonder werkende API-key tijdens een demo.

#### Vast

In de praktijk wordt alleen op **Concurrent Requests (CR)** gehandhaafd — het aantal gelijktijdige verzoeken. Op de overige limieten (RPM, IPTM, OTPM: requests, input-tokens en output-tokens per minuut — zie de [uitleg bij Taalmodellen](../modellen/taalmodellen.md#rate-limits)) geldt een fair-use beleid — het blijft het recht van SSC-ICT om hier ook op te limiteren. Bij overschrijding van je CR ontvang je een `429 Too Many Requests` response.

Moeten we toch op RPM, IPTM of OTPM handhaven, dan doen we dat niet per minuut maar **op uurbasis**: we tellen het verbruik over een heel uur op (bijvoorbeeld IPTM × 60). Zo blijven korte pieken toegestaan en grijpen we alleen in bij structureel te hoog gebruik.

Meer capaciteit nodig? Dan sluit een ander abonnement waarschijnlijk beter aan op je behoefte.

#### Prepaid

Bij Prepaid word je gebruik begrensd door je budget. Verder zijn er geen beperkingen.


> Bron: https://docs.ssc-ict.nl/vlam-api/afname/finops.html

### FinOps — grip op je verbruik

FinOps gaat over inzicht in en sturing op je AI-kosten: wat verbruik je, waar gaat het heen en hoe stuur je bij. Op deze pagina lees je wat eraan komt.

#### Zelf monitoren — vanaf Q4 2026

In **Q4 2026** bieden we tooling aan waarmee je als afnemer zelfstandig je verbruik kunt monitoren. Je hoeft dan niet meer op een rapportage te wachten: je ziet zelf hoeveel je verbruikt en hoe je ervoor staat.

Waar we aan denken:

- **Verbruik per API-key** — zo kun je per project of applicatie zien wat het kost;
- **Verbruik per model** — welk model het grootste deel van je budget of capaciteit gebruikt;
- **Verloop over tijd** — dagelijks en maandelijks, zodat je trends en pieken ziet;
- **Stand van je budget** (Prepaid) — hoeveel er van je ingekochte budget over is;
- **Benutting van je rate limits** (Vast) — hoe vaak je tegen je concurrent requests aanloopt.

!!! info "Nog in ontwikkeling"

    De precieze invulling ligt nog niet vast. Heb je wensen of eisen vanuit je eigen FinOps-proces? Mail het naar [sscictai@minbzk.nl](mailto:sscictai@minbzk.nl) — we nemen het graag mee in het ontwerp.


# Modellen & Prijzen


> Bron: https://docs.ssc-ict.nl/vlam-api/modellen/index.html

### Modellen

Overzicht van alle modellen die via de vlam-api beschikbaar zijn. We hosten primair Mistral-modellen omdat dit een Europese fabrikant is die het toestaat om de modellen on-premise te hosten.

| Categorie | Waarvoor | Status |
|-----------|----------|--------|
| [Taalmodellen](taalmodellen.md) | Tekst begrijpen en genereren | Beschikbaar |
| [Code](code.md) | Programmeren en AI-ondersteunde ontwikkeling | *Aangekondigd* |
| [OCR](ocr.md) | Tekst uit documenten en afbeeldingen | *Aangekondigd* |
| [Embedding](embedding.md) | Zoeken op betekenis, RAG | *Aangekondigd* |
| [Transcriptie](transcriptie.md) | Audio uittypen | *Aangekondigd* |
| [Guardrails](guardrails.md) | In- en output controleren op ongewenst gebruik | *Aangekondigd* |

De **status** volgt de fasen uit [Model levenscyclus](model-levenscyclus.md#fasen): *aangekondigd*, *beschikbaar*, *uitfaseren* of *verwijderd*.

#### Namen van modellen

Elk model heeft twee namen. De **categorie** ligt vast over modelwissels heen; de **modelnaam** verwijst naar het model dat er vandaag achter zit. Achter beide komt de afnamevorm, `-vast` of `-prepaid`.

| Categorie | Draait nu op |
|-------|--------------|
| `vlam-llm-medium-vast` / `-prepaid` | `mistral-medium-3.5-128b-vast` / `-prepaid` |

Gebruik in je code de categorie: dan verhuis je mee naar de opvolger zonder aanpassingen. De actuele lijst haal je op met [`GET /v1/models`](../endpoints/index.md).

Hoe modellen elkaar opvolgen en wat we daarbij garanderen, staat in [Model levenscyclus](model-levenscyclus.md).


> Bron: https://docs.ssc-ict.nl/vlam-api/modellen/taalmodellen.html

### Taalmodellen

Modellen die tekst begrijpen en genereren: samenvatten, herschrijven, vragen beantwoorden, gesprekken voeren. Aan te roepen via [`POST /v1/chat/completions`](../endpoints/taalmodellen.md).

!!! tip "Categorie of modelnaam?"

    Gebruik de categorie als je automatisch geüpdatet wilt worden naar het nieuwste model. Wil je geen stille update, gebruik dan de modelnaam — dan blijf je op dit model tot het wordt verwijderd, en migreer je zelf.

    ```text
    vlam-llm-medium-vast          ← volgt het nieuwste model
    mistral-medium-3.5-128b-vast  ← blijft op dit model
    ```

    Zie [Model levenscyclus](model-levenscyclus.md).

#### Overzicht

| Categorie | Model | Status | Licentie |
|-----------|-------|--------|----------|
| `vlam-llm-medium` | [Mistral Medium 3.5](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B) | Beschikbaar | [Modified MIT](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/blob/main/LICENSE) |
| `vlam-llm-small` | *volgt* | Aangekondigd | *volgt* |

Achter de categorie en de modelnaam komt altijd de afnamevorm: `-vast` of `-prepaid`.

De **status** volgt de fasen uit [Model levenscyclus](model-levenscyclus.md#fasen): *aangekondigd*, *beschikbaar*, *uitfaseren* of *verwijderd*.

`vlam-llm-small` staat op de planning. Welk model erachter komt en wat het gaat kosten, is nog niet bekend.

#### Prijzen

Je neemt een **categorie** af, geen specifiek model. Wisselt het model achter de categorie, dan blijft je prijs binnen je lopende contract gelijk — zie [Model levenscyclus](model-levenscyclus.md).

Weet je nog niet welke afnamevorm bij je past? Zie [Vast vs Prepaid](../afname/vast-vs-prepaid.md) voor het verschil, en de [Keuzehulp](../afname/keuzehulp.md).

##### Vast abonnement

Limieten en prijzen schalen lineair mee met het aantal Concurrent Requests. Per CR:

| Categorie | RPM | IPTM | OTPM | Prijs/maand | Prijs/jaar |
|-----------|-----|------|------|-------------|------------|
| `vlam-llm-medium` | 12 | 32.000 | 4.800 | €1.950 | €23.400 |

Beschikbare stappen: **1, 2, 3, 5, 8, 13, 21, 34, 55, 89 CR**. `vlam-llm-medium` op CR 8 is dus 96 RPM, 256.000 IPTM, 38.400 OTPM en €15.600 per maand.

##### Prepaid

| Categorie | Input tokens | Output tokens |
|-----------|--------------|---------------|
| `vlam-llm-medium` | €1,25 / M tokens | €6,40 / M tokens |

!!! info "Prepaid-tarieven geldig tot 1 januari 2027"

    De prijzen per token gelden tot 1 januari 2027. Daarna volgt een prijsupdate. Het vaste abonnement valt hier niet onder.

#### Rate limits

| Afkorting | Betekenis |
|-----------|-----------|
| CR | Concurrent Requests — maximaal gelijktijdige verzoeken |
| RPM | Requests Per Minute |
| IPTM | Input Tokens Per Minute |
| OTPM | Output Tokens Per Minute |

Deze limieten horen bij het **vaste abonnement**; in de praktijk wordt er alleen gehandhaafd op CR. Op de overige limieten geldt het [fair-use beleid](../afname/fair-use-beleid.md#vast). Bij overschrijding krijg je een `429 Too Many Requests`.


> Bron: https://docs.ssc-ict.nl/vlam-api/modellen/code.html

### Code

Modellen die specifiek zijn toegesneden op softwareontwikkeling: code schrijven en verbeteren, fouten opsporen, refactoren, en AI-ondersteund programmeren in de editor of via een agent.

!!! note "We werken aan een aanbod"

    We zijn bezig met het opbouwen van een aanbod voor deze categorie. Meer daarover volgt. Tot die tijd is [Taalmodellen](taalmodellen.md) de beste keuze voor programmeerwerk.

#### Overzicht

| Categorie | Model | Status | Licentie |
|-----------|-------|--------|----------|
| *volgt* | *volgt* | Aangekondigd | *volgt* |

De **status** volgt de fasen uit [Model levenscyclus](model-levenscyclus.md#fasen): *aangekondigd*, *beschikbaar*, *uitfaseren* of *verwijderd*.

#### Prijzen

Je neemt een **categorie** af, geen specifiek model. Wisselt het model achter de categorie, dan blijft je tarief binnen je lopende contract gelijk — zie [Model levenscyclus](model-levenscyclus.md).

*Tarieven volgen zodra het model beschikbaar is.*


> Bron: https://docs.ssc-ict.nl/vlam-api/modellen/ocr.html

### OCR

Modellen die tekst uitlezen uit documenten en afbeeldingen — gescande stukken, PDF's, formulieren.

!!! warning "Nog niet beschikbaar"

    De route [`POST /v1/ocr`](../endpoints/ocr.md) staat nog dicht en geeft `403 Route not allowed`.

#### Overzicht

| Categorie | Model | Status | Licentie |
|-----------|-------|--------|----------|
| *volgt* | *volgt* | Aangekondigd | *volgt* |

De **status** volgt de fasen uit [Model levenscyclus](model-levenscyclus.md#fasen): *aangekondigd*, *beschikbaar*, *uitfaseren* of *verwijderd*.

#### Prijzen

Je neemt een **categorie** af, geen specifiek model. Wisselt het model achter de categorie, dan blijft je tarief binnen je lopende contract gelijk — zie [Model levenscyclus](model-levenscyclus.md).

*Tarieven volgen zodra het model beschikbaar is.*


> Bron: https://docs.ssc-ict.nl/vlam-api/modellen/embedding.html

### Embedding

Modellen die tekst omzetten naar vectoren, zodat je kunt zoeken op betekenis in plaats van op exacte woorden. De basis onder semantisch zoeken en RAG-toepassingen.

!!! warning "Nog niet beschikbaar"

    De route [`POST /v1/embeddings`](../endpoints/embedding.md) staat nog dicht en geeft `403 Route not allowed`.

#### Overzicht

| Categorie | Model | Status | Licentie |
|-----------|-------|--------|----------|
| `vlam-embed` | [Nemotron 3 Embed 8B](https://huggingface.co/nvidia/Nemotron-3-Embed-8B-BF16) | Aangekondigd | [OpenMDW-1.1](https://openmdw.ai/license/1-1/) |

De **status** volgt de fasen uit [Model levenscyclus](model-levenscyclus.md#fasen): *aangekondigd*, *beschikbaar*, *uitfaseren* of *verwijderd*. Klik op het model voor de modelkaart met specificaties en benchmarks.

#### Prijzen

Embedding is **alleen als prepaid** af te nemen: je koopt vooraf budget in en rekent af per token. Er is geen vast abonnement voor deze categorie. Zie [Vast vs Prepaid](../afname/vast-vs-prepaid.md) voor wat prepaid inhoudt.

| Categorie | Tarief |
|-----------|--------|
| `vlam-embed` | €0,10 / M tokens |

!!! info "Prepaid-tarieven geldig tot 1 januari 2027"

    De prijzen per token gelden tot 1 januari 2027. Daarna volgt een prijsupdate.

Je neemt een **categorie** af, geen specifiek model. Wisselt het model achter de categorie, dan blijft je tarief binnen je lopende contract gelijk — zie [Model levenscyclus](model-levenscyclus.md).


> Bron: https://docs.ssc-ict.nl/vlam-api/modellen/transcriptie.html

### Transcriptie

Modellen die gesproken audio uittypen naar tekst — vergaderingen, interviews, opnames.

!!! warning "Nog niet beschikbaar"

    De route [`POST /v1/audio/transcriptions`](../endpoints/transcriptie.md) staat nog dicht en geeft `403 Route not allowed`.

#### Overzicht

| Categorie | Model | Status | Licentie |
|-----------|-------|--------|----------|
| `vlam-transcribe` | [Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) | Aangekondigd | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |

Parakeet TDT 0.6B v3 transcribeert 25 Europese talen, waaronder Nederlands, en herkent de taal automatisch. Het model zet zelf leestekens en hoofdletters en kan tijdstempels per woord meegeven.

De **status** volgt de fasen uit [Model levenscyclus](model-levenscyclus.md#fasen): *aangekondigd*, *beschikbaar*, *uitfaseren* of *verwijderd*. Klik op het model voor de modelkaart met specificaties en benchmarks.

#### Prijzen

Je neemt een **categorie** af, geen specifiek model. Wisselt het model achter de categorie, dan blijft je tarief binnen je lopende contract gelijk — zie [Model levenscyclus](model-levenscyclus.md).

*Tarieven volgen zodra het model beschikbaar is.*


> Bron: https://docs.ssc-ict.nl/vlam-api/modellen/guardrails.html

### Guardrails

Modellen die de in- en output van AI-toepassingen controleren op ongewenst gebruik — denk aan het detecteren van persoonsgegevens in een prompt, of het herkennen van jailbreak-pogingen. In te zetten als extra beschermingslaag vóór of na je eigen aanroepen van een taalmodel.

!!! note "We werken aan een aanbod"

    We zijn bezig met het opbouwen van een aanbod voor deze categorie. Meer daarover volgt.

#### Overzicht

| Categorie | Model | Status | Licentie |
|-----------|-------|--------|----------|
| *volgt* | *volgt* | Aangekondigd | *volgt* |

De **status** volgt de fasen uit [Model levenscyclus](model-levenscyclus.md#fasen): *aangekondigd*, *beschikbaar*, *uitfaseren* of *verwijderd*.

#### Prijzen

Je neemt een **categorie** af, geen specifiek model. Wisselt het model achter de categorie, dan blijft je tarief binnen je lopende contract gelijk — zie [Model levenscyclus](model-levenscyclus.md).

*Tarieven volgen zodra het model beschikbaar is.*


> Bron: https://docs.ssc-ict.nl/vlam-api/modellen/model-levenscyclus.html

### Model levenscyclus

Modellen komen en gaan. Ongeveer elke drie maanden verschijnt er een nieuwe generatie, en wat vandaag het beste model in zijn klasse is, is dat over een half jaar niet meer. Deze pagina beschrijft wat dat voor jou betekent: wat we garanderen, hoe een modelwissel verloopt, en hoe je je koppeling zo bouwt dat je er geen last van hebt.

!!! info "Geldt niet voor proof-of-concepts"

    Dit beleid geldt voor pilots en productie. Voor een [proof-of-concept](../afname/proof-of-concept.md) kunnen modellen op elk moment wijzigen: we mailen erover en verplaatsen je naar een vergelijkbaar of beter model, maar er gaat geen aankondiging aan vooraf en er is geen uitfaseerfase.

#### Wat we garanderen

!!! warning "Geen garantie op blijvende beschikbaarheid van een specifiek model"

    Bij afname garanderen we niet dat we precies dít model blijven aanbieden. Wat we wél beloven: we bieden altijd een model aan dat **ten minste zo goed** is, met ratelimits die **ten minste zo ruim** zijn, tegen **ten hoogste dezelfde prijs** binnen je lopende contract. Het vervangende model kiezen we met inachtneming van de *Visie op de inzet van GenAI-modellen* van CIO Rijk.

De garantie geldt per categorie, niet per model. Neem je [Taalmodellen](taalmodellen.md) af op CR 8, dan houd je die capaciteit op een taalmodel van minstens gelijke kwaliteit — ook als de naam eronder verandert.

#### Categorie en modelnaam

Elk model heeft twee namen, en de keuze daartussen bepaalt of een modelwissel je raakt.

| | Voorbeeld | Bij een modelwissel |
|---|---|---|
| **Categorie** | `vlam-llm-medium-vast` | Wijst automatisch naar het opvolgende model. Je code blijft ongewijzigd. |
| **Modelnaam** | `mistral-medium-3.5-128b-vast` | Blijft op dit model tot het wordt verwijderd. Daarna moet je zelf overstappen. |

!!! tip "Gebruik de categorie, tenzij je een goede reden hebt"

    De categorie is de aanbevolen keuze: je krijgt verbeteringen zonder werk. Kies de modelnaam alleen als je afhankelijk bent van exact gedrag — bijvoorbeeld omdat je prompts of evaluaties op dit model zijn afgestemd, of omdat een audit vastlegt welk model een besluit heeft ondersteund. Reken er dan op dat je periodiek zelf moet migreren.

#### Fasen

Een model doorloopt vier fasen.

| Fase | Wat het betekent | Kun je het gebruiken? |
|------|------------------|----------------------|
| **Aangekondigd** | Het model is aangekondigd, maar draait nog niet. Naam en prijzen kunnen nog wijzigen. | Nee |
| **Beschikbaar** | Het model draait in productie en valt onder de garantie hierboven. | Ja |
| **Uitfaseren** | Er is een opvolger. Het model blijft werken, maar krijgt geen nieuwe capaciteit meer en wordt op een aangekondigde datum verwijderd. | Ja |
| **Verwijderd** | Het model is weg. Verzoeken met de modelnaam geven `400 Invalid model name`. | Nee |

Een categorie verhuist bij het ingaan van de fase *uitfaseren* naar het opvolgende model. Wie de categorie gebruikt merkt dus alleen dat de antwoorden veranderen, niet dat er iets stukgaat.

#### Aankondiging

We werken niet met vaste termijnen. Zodra een model de fase *uitfaseren* ingaat, kondigen we dat aan — en in die aankondiging staat hoe lang het model nog beschikbaar blijft.

Zo kunnen we de overgangsperiode afstemmen op wat de wissel vraagt: een opvolger die zich vrijwel identiek gedraagt heeft minder tijd nodig dan een die andere prompts vergt. Wacht dus niet op een standaardtermijn, maar op de aankondiging zelf.

#### Wat wij doen bij een wissel

1. We kondigen de wissel aan, met de datum en het opvolgende model.
2. Het nieuwe model komt beschikbaar naast het oude, zodat je kunt vergelijken.
3. De categorie verhuist naar het nieuwe model.
4. Het oude model blijft onder zijn modelnaam bereikbaar tot de verwijderdatum.

#### Wat je zelf kunt doen

- **Gebruik de categorie** in productiecode.
- **Leg het model vast in je logging.** Elk antwoord bevat het veld `model`; door dat te bewaren weet je achteraf welk model een bepaald antwoord gaf.
- **Houd een kleine evaluatieset bij.** Een handvol representatieve prompts met verwachte uitkomsten laat je binnen een uur zien of een opvolger voor jouw toepassing goed genoeg is.
- **Zet het model in configuratie, niet in code.** Dan is overstappen een instelling en geen release.
- **Controleer de modellijst periodiek** met [`GET /v1/models`](../endpoints/index.md).


# Endpoints


> Bron: https://docs.ssc-ict.nl/vlam-api/endpoints/index.html

### Endpoints

De vlam-api is **OpenAI-compatibel**: bestaande clients en SDK's werken door alleen de base URL en de sleutel om te zetten. Onder water draait een LiteLLM-proxy voor het GPU-cluster van SSC-ICT.

Base URL: `https://vlam-api.overheid-i.nl/v1`

!!! warning "Alleen bereikbaar via Partner-I"

    Om veiligheidsredenen is de API uitsluitend benaderbaar via het Rijksoverheidsnetwerk Partner-I. Vanaf het open internet is `vlam-api.overheid-i.nl` niet te bereiken.

| Endpoint | Doel | Status |
|----------|------|--------|
| [Taalmodellen](taalmodellen.md) — `POST /v1/chat/completions` | Tekst genereren, redeneren, tool-calling | Beschikbaar |
| [OCR](ocr.md) — `POST /v1/ocr` | Tekst uit documenten en afbeeldingen | *Nog niet beschikbaar* |
| [Embedding](embedding.md) — `POST /v1/embeddings` | Tekst omzetten naar vectoren | *Nog niet beschikbaar* |
| [Transcriptie](transcriptie.md) — `POST /v1/audio/transcriptions` | Audio uittypen | *Nog niet beschikbaar* |
| `POST /v1/responses` | OpenAI Responses API | *Niet beschikbaar* |
| `GET /v1/models` | Beschikbare modellen opvragen | Beschikbaar |
| `GET /health/liveliness` | Controleren of de API bereikbaar is | Beschikbaar |

!!! tip "`/v1` mag je weglaten"

    `/models` en `/chat/completions` werken net zo goed als `/v1/models` en `/v1/chat/completions`. Gebruik de `/v1`-variant: die verwachten de OpenAI-SDK's.

!!! info "Niet-beschikbare routes geven een `403`"

    De proxy werkt met een lijst toegestane routes. Een route die er niet op staat antwoordt met `403 Access forbidden: Route /v1/... not allowed` — dat gaat dus niet over je sleutel.

#### Verbinding

Twee dingen moeten kloppen voordat een verzoek aankomt:

1. Je zit op het Rijksoverheidsnetwerk Partner-I (bekabeld, wifi of VPN). De API is om veiligheidsredenen alleen daarbinnen benaderbaar: buiten Partner-I bestaat `vlam-api.overheid-i.nl` simpelweg niet.
2. De **Rijksdienst Root CA** staat als vertrouwd in je certificaatopslag. Zonder die root weigert de client de verbinding nog vóór er een byte over de lijn gaat.

!!! tip "Een mislukte verbinding ziet er in beide gevallen hetzelfde uit"

    Browsers geven bij allebei dezelfde kale melding (`Failed to fetch`, `TypeError`). Controleer dus altijd beide oorzaken voordat je verder zoekt.

#### Authenticatie

Elk verzoek stuurt de sleutel mee als bearer-token:

```
Authorization: Bearer $VLAM_API_KEY
```

Zie [Proof-of-concept](../afname/proof-of-concept.md) voor het aanvragen van een sleutel.

Het schema `Token` wordt ook geaccepteerd — dat staat in oudere documentatie. Beide werken; `Bearer` is wat de OpenAI-SDK's vanzelf sturen.

#### Beschikbaarheid controleren

`GET /health/liveliness` zegt of de API draait. Deze route heeft geen sleutel nodig, en is dus geschikt voor een monitoringscontrole:

```bash
curl https://vlam-api.overheid-i.nl/health/liveliness
```

```json
"I'm alive!"
```


> Bron: https://docs.ssc-ict.nl/vlam-api/endpoints/taalmodellen.html

### Taalmodellen

`POST /v1/chat/completions`

Genereer tekst op basis van een gesprek. Dit endpoint volgt de OpenAI chat-completions-specificatie, dus de officiële OpenAI-SDK's werken zonder aanpassing — je zet alleen de base URL en de sleutel om.

#### Client opzetten

=== "Python"

    ```bash
    pip install openai
    ```

    ```python
    import os
    from openai import OpenAI

    client = OpenAI(
        base_url="https://vlam-api.overheid-i.nl/v1",
        api_key=os.environ["VLAM_API_KEY"],
    )
    ```

    De voorbeelden hieronder gebruiken deze `client`.

=== "curl"

    ```bash
    export VLAM_API_KEY="jouw-sleutel"
    ```

    Test de verbinding met een eerste verzoek:

    ```bash
    curl https://vlam-api.overheid-i.nl/v1/models \
      -H "Authorization: Bearer $VLAM_API_KEY"
    ```

#### Model kiezen

Je geeft in `model` een **categorie** op of een **modelnaam**. Achter beide komt de afnamevorm — `-vast` of `-prepaid`.

!!! tip "Gebruik de categorie"

    Met de categorie word je automatisch geüpdatet naar het nieuwste model. Wil je geen stille update, gebruik dan de modelnaam — dan blijf je op dat model tot het wordt verwijderd, en migreer je zelf. Zie [Model levenscyclus](../modellen/model-levenscyclus.md).

Welke categorieën er zijn en welk model er vandaag achter zit, staat bij [Modellen & Prijzen](../modellen/index.md). De actuele lijst haal je ook zelf op:

=== "Python"

    ```python
    for model in client.models.list():
        print(model.id)
    ```

=== "curl"

    ```bash
    curl https://vlam-api.overheid-i.nl/v1/models \
      -H "Authorization: Bearer $VLAM_API_KEY"
    ```

#### Basisverzoek

=== "Python"

    ```python
    antwoord = client.chat.completions.create(
        model="vlam-llm-medium-vast",
        messages=[
            {"role": "system", "content": "Je bent een behulpzame assistent die antwoordt in het Nederlands."},
            {"role": "user", "content": "Leg in één zin uit wat een taalmodel is."},
        ],
    )

    print(antwoord.choices[0].message.content)
    ```

=== "curl"

    ```bash
    curl -X POST https://vlam-api.overheid-i.nl/v1/chat/completions \
      -H "Authorization: Bearer $VLAM_API_KEY" \
      -H "Content-Type: application/json" \
      -d '{
        "model": "vlam-llm-medium-vast",
        "messages": [
          {"role": "system", "content": "Je bent een behulpzame assistent die antwoordt in het Nederlands."},
          {"role": "user", "content": "Leg in één zin uit wat een taalmodel is."}
        ]
      }'
    ```

#### Response

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1706000000,
  "model": "vlam-llm-medium-vast",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Een taalmodel is een systeem dat op basis van patronen in tekst voorspelt welk woord logischerwijs volgt."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 32,
    "completion_tokens": 24,
    "total_tokens": 56
  }
}
```

#### Parameters

| Parameter | Type | Verplicht | Beschrijving |
|-----------|------|-----------|--------------|
| `model` | string | Ja | Model ID, zie [Model kiezen](#model-kiezen) |
| `messages` | array | Ja | De gespreksgeschiedenis |
| `stream` | boolean | Nee | Antwoord bij beetjes terugsturen (standaard `false`) |
| `temperature` | float | Nee | Hoe voorspelbaar het antwoord is (0.0 – 1.0) |
| `max_tokens` | integer | Nee | Maximum aantal tokens in het antwoord |
| `top_p` | float | Nee | Nucleus sampling (0.0 – 1.0) |
| `tools` | array | Nee | Beschikbare functies, zie [Tool-calling](#tool-calling) |
| `response_format` | object | Nee | Antwoord dwingen in JSON, zie [Gestructureerde output](#gestructureerde-output) |
| `reasoning_effort` | string | Nee | Redeneerinspanning, zie [Redeneren](#redeneren) |

##### Berichten

| Rol | Betekenis |
|-----|-----------|
| `system` | Instructie vooraf: toon, taal, kaders |
| `user` | Wat de gebruiker vraagt |
| `assistant` | Wat het model eerder antwoordde |
| `tool` | Het resultaat van een functie-aanroep |

#### Streaming

Met `stream: true` komt het antwoord binnen als **Server-Sent Events**, in stukjes, terwijl het model nog schrijft. Voor alles wat iemand live meeleest is dit het verschil tussen "reageert direct" en "lijkt vastgelopen".

=== "Python"

    ```python
    stream = client.chat.completions.create(
        model="vlam-llm-medium-vast",
        messages=[{"role": "user", "content": "Schrijf een kort gedicht over regen."}],
        stream=True,
    )

    for chunk in stream:
        stukje = chunk.choices[0].delta.content
        if stukje:
            print(stukje, end="", flush=True)
    ```

=== "curl"

    ```bash
    curl -N -X POST https://vlam-api.overheid-i.nl/v1/chat/completions \
      -H "Authorization: Bearer $VLAM_API_KEY" \
      -H "Content-Type: application/json" \
      -H "Accept: text/event-stream" \
      -d '{
        "model": "vlam-llm-medium-vast",
        "messages": [{"role": "user", "content": "Schrijf een kort gedicht over regen."}],
        "stream": true
      }'
    ```

!!! warning "Stuur `Accept: text/event-stream` expliciet mee"

    Proxies tussen jou en het cluster besluiten mede op dit veld of ze het antwoord doorgeven zoals het binnenkomt of eerst in zijn geheel bufferen. Zonder deze header krijg je een stream die technisch klopt, maar in één klap aankomt — precies het gedrag dat je met streamen wilde vermijden. (`curl -N` schakelt daarnaast de buffering van curl zélf uit.)

##### Formaat van de stream

Elke gebeurtenis is een regel die begint met `data:`. De stream sluit af met `data: [DONE]`.

```
data: {"choices":[{"delta":{"role":"assistant","content":""}}]}

data: {"choices":[{"delta":{"content":"De"}}]}

data: {"choices":[{"delta":{"content":" regen"}}]}

data: {"choices":[{"delta":{},"finish_reason":"stop"}]}

data: [DONE]
```

Velden die in `delta` kunnen voorkomen:

| Veld | Betekenis |
|------|-----------|
| `content` | Een stukje van het antwoord |
| `reasoning_content` | Een stukje van het denkwerk, vóór het antwoord begint |
| `tool_calls` | Een groeiende functie-aanroep, zie [Tool-calling](#tool-calling) |

##### Tokengebruik bij streamen

Standaard bevat een stream geen `usage`. Vraag hem apart aan met `stream_options`; het komt dan in de laatste chunk vóór `[DONE]`:

=== "Python"

    ```python
    stream = client.chat.completions.create(
        model="vlam-llm-medium-vast",
        messages=[{"role": "user", "content": "..."}],
        stream=True,
        stream_options={"include_usage": True},
    )

    for chunk in stream:
        if chunk.usage:
            print(chunk.usage.total_tokens)
    ```

=== "curl"

    ```json
    {
      "model": "vlam-llm-medium-vast",
      "messages": [{"role": "user", "content": "..."}],
      "stream": true,
      "stream_options": {"include_usage": true}
    }
    ```

De laatste chunk ziet er dan zo uit:

```json
{"choices":[{"index":0,"delta":{}}],
 "usage":{"prompt_tokens":23,"completion_tokens":22,"total_tokens":45,
          "completion_tokens_details":{"reasoning_tokens":0}}}
```

##### Stream handmatig uitlezen

Gebruik je geen SDK — bijvoorbeeld in de browser — dan lees je de Server-Sent Events zelf uit:

```javascript
const res = await fetch('https://vlam-api.overheid-i.nl/v1/chat/completions', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${sleutel}`,
    'Accept': 'text/event-stream'
  },
  body: JSON.stringify({
    model: 'vlam-llm-medium-vast',
    messages: [{ role: 'user', content: 'Schrijf een kort gedicht over regen.' }],
    stream: true
  })
});

const reader = res.body.getReader();
const decoder = new TextDecoder();
let buffer = '';

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  buffer += decoder.decode(value, { stream: true });

  // Op regels knippen; de laatste regel kan nog half zijn.
  const regels = buffer.split('\n');
  buffer = regels.pop() ?? '';

  for (const regel of regels) {
    if (!regel.startsWith('data:')) continue;
    const data = regel.slice(5).trim();
    if (!data || data === '[DONE]') continue;

    const chunk = JSON.parse(data);
    const stukje = chunk.choices?.[0]?.delta?.content;
    if (stukje) process.stdout.write(stukje);
  }
}
```

!!! tip "Knip op regels, niet op netwerkpakketten"

    Een pakket eindigt zelden precies op een regeleinde. Houd wat overblijft in een buffer tot de volgende ronde — anders sneuvelt af en toe een stukje tekst, en dat merk je pas bij lange antwoorden.

#### Redeneren

Het model kan eerst nadenken voordat het antwoordt. Dat denkwerk komt terug in `reasoning_content` — apart van het antwoord, zodat je het kunt tonen of negeren.

=== "Python"

    ```python
    antwoord = client.chat.completions.create(
        model="vlam-llm-medium-vast",
        messages=[{"role": "user", "content": "..."}],
        extra_body={
            "reasoning_effort": "high",
            "allowed_openai_params": ["reasoning_effort"],
        },
    )

    print(antwoord.choices[0].message.reasoning_content)  # het denkwerk
    print(antwoord.choices[0].message.content)            # het antwoord
    ```

=== "curl"

    ```json
    {
      "model": "vlam-llm-medium-vast",
      "messages": [{"role": "user", "content": "..."}],
      "reasoning_effort": "high",
      "allowed_openai_params": ["reasoning_effort"]
    }
    ```

!!! info "`allowed_openai_params` is nodig"

    De proxy valideert parameters streng en laat `reasoning_effort` alleen door als je hem expliciet toestaat. Zonder dat veld krijg je een `400`:

    ```
    litellm.UnsupportedParamsError: openai does not support parameters:
    ['reasoning_effort'], for model=...
    ```

In de praktijk worden twee niveaus gehonoreerd: `none` en `high`.

#### Tool-calling

Je beschrijft welke functies er zijn; het model bepaalt of het er één wil aanroepen. De werkwijze in vier stappen:

1. Je definieert de beschikbare functies in `tools`
2. Het model antwoordt met `finish_reason: "tool_calls"` en de gewenste aanroep
3. Je voert de functie zelf uit en stuurt het resultaat terug als bericht met rol `tool`
4. Het model formuleert een antwoord op basis van het resultaat

```json
{
  "model": "vlam-llm-medium-vast",
  "messages": [{"role": "user", "content": "Wat is het weer in Amsterdam?"}],
  "tools": [
    {
      "type": "function",
      "function": {
        "name": "get_weather",
        "description": "Haal het huidige weer op voor een locatie",
        "parameters": {
          "type": "object",
          "properties": {
            "location": {"type": "string", "description": "De stad, bijv. Amsterdam"}
          },
          "required": ["location"]
        }
      }
    }
  ]
}
```

Het model antwoordt dan met een `tool_calls`-veld in plaats van `content`:

```json
{
  "role": "assistant",
  "content": null,
  "tool_calls": [
    {
      "id": "call_xyz",
      "type": "function",
      "function": {"name": "get_weather", "arguments": "{\"location\": \"Amsterdam\"}"}
    }
  ]
}
```

Het resultaat stuur je terug met de rol `tool` en het bijbehorende `tool_call_id`:

```json
{
  "role": "tool",
  "tool_call_id": "call_xyz",
  "content": "{\"temperature\": 18, \"condition\": \"bewolkt\"}"
}
```

Met `tool_choice` stuur je het gedrag: `auto` (standaard), `none`, of een specifieke functie.

##### Tool-calling bij streamen

Bij streamen komt een aanroep in stukjes binnen. Plak de `arguments` per `index` aan elkaar tot de stream klaar is — pas dan is het geldige JSON:

```python
tools = {}

for chunk in stream:
    for tc in chunk.choices[0].delta.tool_calls or []:
        acc = tools.setdefault(tc.index, {"id": "", "naam": "", "argumenten": ""})
        if tc.id:
            acc["id"] = tc.id
        if tc.function and tc.function.name:
            acc["naam"] = tc.function.name
        if tc.function and tc.function.arguments:
            acc["argumenten"] += tc.function.arguments

### Pas na afloop van de stream is `argumenten` geldige JSON:
argumenten = {i: json.loads(t["argumenten"]) for i, t in tools.items()}
```

#### Gestructureerde output

Dwing het antwoord in een JSON-schema met `response_format`. Het model levert dan gegarandeerd geldige JSON volgens jouw schema:

```json
{
  "model": "vlam-llm-medium-vast",
  "messages": [
    {"role": "user", "content": "Extraheer de naam en leeftijd uit: Jan is 25 jaar oud."}
  ],
  "response_format": {
    "type": "json_schema",
    "json_schema": {
      "name": "persoon",
      "schema": {
        "type": "object",
        "properties": {
          "naam": {"type": "string"},
          "leeftijd": {"type": "integer"}
        },
        "required": ["naam", "leeftijd"]
      }
    }
  }
}
```

Het antwoord komt als JSON-string in `content`: `"{\"naam\": \"Jan\", \"leeftijd\": 25}"`.

Voor simpele JSON zonder schema kun je `{"type": "json_object"}` gebruiken; zeg dan wel in je prompt dat je JSON verwacht.

#### Gespreksgeschiedenis terugsturen

Stuur eerdere antwoorden terug als gewone tekst in `content`. Krijg je van een redenerend model een `content` die een **lijst** blokken is, maak die dan plat vóór je hem meestuurt:

```python
def plat(bericht):
    if bericht["role"] == "assistant" and isinstance(bericht["content"], list):
        tekst = "".join(deel["text"] for deel in bericht["content"] if deel["type"] == "text")
        return {**bericht, "content": tekst}
    return bericht


berichten = [plat(b) for b in berichten]
```

!!! warning "Anders struikelt de proxy"

    Een lijst waar een string wordt verwacht levert `sequence item 0: expected str instance, list found`. Dat gebeurt vooral bij tool-lussen, want die sturen het antwoord van de vorige stap altijd mee. Het denkwerk zelf hoeft niet terug de leiding in.

#### Foutmeldingen

| Status | Betekenis | Wat te doen |
|--------|-----------|-------------|
| `400` | Onbekend model | `Invalid model name passed in model=...` — zie [Model kiezen](#model-kiezen) |
| `400` | Parameter niet toegestaan | `UnsupportedParamsError` — zie [Redeneren](#redeneren) |
| `401` / `403` | Sleutel ongeldig of geen toegang tot deze route | Controleer je vlam-sleutel; `Route not allowed` betekent dat het endpoint (nog) niet voor jou openstaat |
| `404` | Het pad bestaat niet | Controleer de URL; zie [Endpoints](index.md) voor de beschikbare routes |
| `405` | Verkeerde methode | Het pad bestaat wel, maar verwacht bijvoorbeeld `POST` in plaats van `GET` |
| `429` | Te veel gelijktijdige verzoeken | Je CR-limiet is overschreden. Wacht en probeer opnieuw; zie de [rate limits](../modellen/taalmodellen.md#vast-abonnement) |
| `500` | Interne serverfout | Probeer opnieuw; blijft het staan, meld het bij SSC-ICT |
| `502` | Geen verbinding met het model | De proxy bereikte de achterliggende dienst niet — probeer opnieuw |
| `504` | Het model antwoordde niet op tijd | Meestal een zwaar verzoek onder drukte; probeer het met minder context |
| *geen antwoord* | Verbinding komt niet tot stand | Controleer Partner-I en de Rijksdienst Root CA, zie [Endpoints](index.md#verbinding) |


> Bron: https://docs.ssc-ict.nl/vlam-api/endpoints/ocr.html

### OCR

`POST /v1/ocr`

Tekst uitlezen uit documenten en afbeeldingen.

!!! warning "Nog niet beschikbaar"

    Deze route staat nog niet open op de vlam-api: een verzoek levert `403 Route not allowed`. Zodra het endpoint beschikbaar is, komt de documentatie hier te staan.

Zie [Modellen & Prijzen › OCR](../modellen/ocr.md) voor het beoogde model en de tarieven.


> Bron: https://docs.ssc-ict.nl/vlam-api/endpoints/embedding.html

### Embedding

`POST /v1/embeddings`

Tekst omzetten naar vectoren, voor zoeken op betekenis en RAG-toepassingen.

!!! warning "Nog niet beschikbaar"

    Deze route staat nog niet open op de vlam-api: een verzoek levert `403 Route not allowed`. Zodra het endpoint beschikbaar is, komt de documentatie hier te staan.

Zie [Modellen & Prijzen › Embedding](../modellen/embedding.md) voor het beoogde model en de tarieven.


> Bron: https://docs.ssc-ict.nl/vlam-api/endpoints/transcriptie.html

### Transcriptie

`POST /v1/audio/transcriptions`

Audio uittypen naar tekst.

!!! warning "Nog niet beschikbaar"

    Deze route staat nog niet open op de vlam-api: een verzoek levert `403 Route not allowed`. Zodra het endpoint beschikbaar is, komt de documentatie hier te staan.

Zie [Modellen & Prijzen › Transcriptie](../modellen/transcriptie.md) voor het beoogde model en de tarieven.


> Bron: https://docs.ssc-ict.nl/vlam-api/veelgestelde-vragen.html

## Veelgestelde vragen

### Algemeen

??? question "Wat is vlam?"
    Vlam staat voor Veilige Lokale AI-Modellen. Het is het project van SSC-ICT dat AI-modellen veilig, snel en schaalbaar naar productie brengt binnen de Rijksoverheid. Vlam kan het beste worden gezien als AI-as-a-Service (AIaaS): geavanceerde AI-modellen beschikbaar gesteld en gehost vanuit het eigen GPU-cluster van SSC-ICT.

??? question "Wat maakt vlam veiliger dan andere tools?"
    Vlam draait op de lokale infrastructuur van SSC-ICT. Alle data, servers en AI-modellen blijven in Nederland en binnen het Rijk. De omgeving wordt ingericht volgens de uitgangspunten van de BIO en er wordt rekening gehouden met Nederlandse en Europese wetgeving. De formele BIO-compliance wordt naar verwachting in Q4 2026 afgerond; pas daarna kan departementaal vertrouwelijke informatie (BBN2) worden verwerkt.

??? question "Vanaf welk netwerk kan ik vlam-api gebruiken?"
    Om veiligheidsredenen is vlam-api uitsluitend benaderbaar via het Rijksoverheidsnetwerk Partner-I. Vanaf het open internet is de API niet te bereiken. Zie [Endpoints](endpoints/index.md#verbinding).

??? question "Wie bouwt de software van vlam?"
    Vlam is samengesteld uit open source softwarecomponenten en frameworks.

??? question "Worden er binnen vlam zelf AI-modellen ontwikkeld of getraind?"
    Nee. Binnen vlam worden geen eigen modellen ontwikkeld of getraind. De invoer en uitvoer van de modellen worden niet opgeslagen of gebruikt voor training.

??? question "Hosten jullie ook andere modellen op verzoek?"
    Nee. In 2026 doen we geen maatwerk en bieden we alleen modellen aan uit onze [modelselectie](modellen/index.md). Je kunt wel een verzoek doen of we een specifiek Mistral-model kunnen gaan hosten.

### Data en privacy

??? question "Welke data mag ik verwerken via vlam-api?"
    Momenteel mag alleen informatie van BBN1-niveau worden gebruikt: openbare of laaggevoelige informatie. Zodra de formele BIO-compliance is afgerond (naar verwachting Q4 2026) kan ook departementaal vertrouwelijke informatie (BBN2) worden verwerkt.

??? question "Wat gebeurt er met mijn data?"
    Binnen vlam wordt geen gebruikersdata opgeslagen of gelogd. Gegevens worden versleuteld tijdens transport.

??? question "Moet er een DPIA uitgevoerd worden?"
    Afnemers zijn zelf verantwoordelijk voor het DPIA-proces, inclusief een pre-scan DPIA. SSC-ICT kan de onderliggende techniek toelichten in een technische DPIA, die op verzoek wordt verstrekt.

### Milieu-impact

??? question "Wat is de milieu-impact van vlam?"
    AI vraagt veel rekenkracht en energie. De modellen draaien op lokale infrastructuur, waardoor het energieverbruik inzichtelijk en beheersbaar is. Bij het ontwerp wordt rekening gehouden met efficiënt hardwaregebruik, bijvoorbeeld door autoscaling.

??? question "Hoe kan ik als afnemer de milieu-impact beperken?"
    - Gebruik AI alleen als het echt toegevoegde waarde heeft
    - Vermijd het onnodig genereren van lange teksten of herhaalde opdrachten
    - Plan grote taken buiten piekuren als dat mogelijk is

### Ethiek en wetgeving

??? question "Hoe zit het met de AI-verordening?"
    Afname van vlam-api is alleen mogelijk voor projecten met risicoprofiel **laag risico** volgens de EU AI Act — zie de [aansluitvoorwaarden](afname/proof-of-concept.md). Als afnemer ben je zelf verantwoordelijk voor de naleving van de AI-verordening binnen je eigen toepassing.

??? question "Wat zijn de ethische richtlijnen voor AI-gebruik binnen de Rijksoverheid?"
    De Rijksoverheid volgt de Europese AI-verordening. Belangrijke uitgangspunten zijn transparantie (gebruikers begrijpen wanneer zij met AI interacteren), menselijk toezicht (AI mag nooit geautomatiseerde beslissingen nemen over mensen) en rechtvaardigheid (AI mag geen groepen benadelen).
