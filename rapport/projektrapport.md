# The Wall i OKD 4.22
## Projektrapport · Containerteknik · Daria · 2026-11-27

### 1. Arkitektur, images och ansvar

The Wall är en Flask-applikation som skriver och läser PostgreSQL. I projektet `student-daria-h-hotmail-com` ligger web och databas i skilda Deployments. Webben har två repliker i vila och en CPU-baserad HPA som får öka till tre; DB har en Pod. En intern ClusterIP-Service (`wall-db:5432`) namnger databasen för webben. En annan intern Service skickar port 80 vidare till Gunicorns port 8080. En edge-Route avslutar TLS och skickar HTTP vidare i klustret; en regel omdirigerar inkommande HTTP till HTTPS. PVC `wall-db-data` monteras där PostgreSQL lagrar data.

En container-image innehåller ett applikationsfilesystem och metadata, men delar värdoperativsystemets kernel och resurshantering. En virtuell maskin presenterar virtuell hårdvara och kör ett eget gästoperativsystem. Det betyder inte att containern ensam säkrar applikationen: OKD schemalägger processen, begränsar resurser, ansluter Service/Route och monterar lagring, medan bilden måste vara kompatibel med nodernas CPU-arkitektur och säkerhetskrav. Vi byggde `linux/amd64` OCI-images med Podman 6.2.1. OKD körde PostgreSQL 16 från kursens digest-pinnade image och Python 3.12-slim för webben.

V1 baseras på upstream-commit `caa199b60b0218675bc2156f0dff00131d464512`; blob-ID för `app.py` och `requirements.txt` jämfördes. V2 ändrar enbart HTML-rubriken till `THE WALL V2_`. `Containerfile` och `start.sh` är egna tillägg. Startskriptet kör `initialize()` före Gunicorn. Det behövs eftersom vanlig Gunicorn-import av `app:app` annars inte anropar initieringen. PostgreSQL-bilden konfigureras via `POSTGRESQL_USER`, `POSTGRESQL_PASSWORD` och `POSTGRESQL_DATABASE`; applikationskontot kan skapa sin tabell men ska inte få superuser-rättigheter.

I den här kurslösningen ansvarar appägaren för kod, image, schemaändringar, Secret, funktionstest och återställningsplan. Plattformslagret ansvarar för OKD-kontrollplan, noder, ingress, CSI/storage class och klusterdrift. Exakta servicegränser behöver bekräftas med plattformsägaren i en riktig organisation. Projektägaren måste ändå följa upp quotas, Pod-status och volymens hälsa. Images publicerades som `docker.io/dariadevops2/the-wall:v1` och `:v2`; driftmanifestet använder V2:s digest för att deploymenten inte ska ändras när en tag flyttas.

---

### 2. Åtkomst och säkerhetsmodell

Webben saknar inloggning. Alla som kan nå Route-adressen kan läsa de senaste hundra posterna och posta valfri författare/text som formuläret accepterar. Detta är lämpligt för en övning men inte för en anslagstavla där avsändare eller målgrupp ska vara begränsad. En produktionsversion behöver en identitetsleverantör (exempelvis OIDC), serververifierad identitet, sessionscookie med `Secure`, `HttpOnly` och `SameSite`, CSRF-skydd, auktorisering per roll och loggning av administrativa händelser. Det är ett designförslag; ingen login-funktion har byggts eller testats.

Route använder klustrets edge TLS och HTTP omdirigeras till HTTPS. App- och DB-trafik inne i projektet går över HTTP/PostgreSQL-protokoll; Route-konfigurationen i detta projekt ger inte end-to-end TLS till Podden. NetworkPolicy väljer DB-Pods med `app=wall-db` och tillåter inkommande TCP 5432 från Pods märkta `app=wall-web`. En vanlig tillfällig Pod med andra labels kunde läsa via web-Service men dess nya TCP-anslutning till DB blockerades inom tre sekunder. DB-autentisering begränsar åtkomst även när paket når processen. Dessa skydd kompletterar varandra men ersätter inte varandra.

En användare med höga projekträttigheter kan skapa en Pod med tillåten label, ändra Deployment/selectors, läsa Secret eller ta bort NetworkPolicy. Label-baserad isolering skyddar alltså mot oavsiktliga och normala workloads, inte mot en projektadministratör som kontrollerar API-resurserna. Det tilldelade kontot kunde inte lista RoleBindings, så jag gör inget påstående om de exakta kursbehörigheterna. Säkerhetsfält i båda Deployments kräver non-root, saknar privilege escalation, droppar alla capabilities och använder RuntimeDefault seccomp. Klustret tilldelade UID 1001100000 till både app och DB.

ConfigMap innehåller DB_HOST, DB_PORT och DB_NAME. Python bygger `DB_CONFIG` när modulen importeras och miljövariabler i en Pod är fixerade under processens livstid. I C1 ändrades DB_PORT 5432 till 05432: gamla Pods behöll 5432, nya efter rollout såg 05432. Efter återställning av ConfigMap och ytterligare rollout fungerade appen igen. Lösenordsbyte kräver mer: PostgreSQL-rollens hash måste ändras med SQL, Kubernetes Secret uppdateras och webbprocesser måste ersättas. `POSTGRESQL_PASSWORD` bootstrappas bara vid första skapandet av databasen och byter inte lösenordet på en existerande roll.

---

### 3. Kapacitet, probes och beständig data

Webben begär 100m CPU/128Mi och begränsas till 500m/256Mi. DB begär 250m/512Mi och begränsas till 1 CPU/1Gi. Gunicorn använder två workers med två threads per worker. De värdena är startpunkter validerade med korta GET-omgångar, inte produktionsgarantier. `/health` svarar utan DB-fråga och passar liveness/startup; readiness anropar `/`, som läser tabellen. DB använder `pg_isready` för startup/readiness/liveness. Appens initialize-funktion gör högst 30 försök, med upp till tre sekunders anslutningstimeout och två sekunders väntan, så startup-fönstret sattes till 240 sekunder. PostgreSQL-proben kontrollerar att databasen accepterar anslutningar, inte att varje applikationsfråga är korrekt.

HPA målades mot 50 procent av CPU-request, min 2 och max 3. En lastgenerator gjorde GET `/` genom web-Service i 60 sekunder per omgång, först med två och sedan åtta samtidiga klienter, med fem sekunders request-timeout. Vid concurrency 8 blev 8 845 av 8 853 svar HTTP 200 och åtta klienter fick timeout. HPA nådde tre repliker och cirka 418–428 procent av CPU-request. En webb-Pod nådde omkring 493m mot 500m limit; DB låg omkring 440–453m mot 1 CPU-limit. Efter lasten låg HPA kvar på tre under scale-down-fönstret och gick sedan tillbaka till två.

Det observerade första taket var webbens CPU och HPA:s maxrepliker, inte PostgreSQLs anslutningsantal. `pg_stat_activity` snapshots visade som mest tre aktiva sessioner och DB hade CPU-utrymme kvar. Detta är bara en slutsats för de korta GET-testen. Varje Gunicorn request-thread kan skapa en DB-anslutning; 2 workers × 2 threads × 3 Pods ger ett teoretiskt tak om 12 samtidiga anslutningar. Fler web-Pods kan därför flytta nästa flaskhals till DB CPU, minne, disk eller anslutningsgräns. Nästa kapacitetsprov bör använda realistisk läs-/skrivmix, längre varaktighet, latency percentiler och samtidiga DB-mätvärden; ett connection pool kan begränsa antalet backend-sessioner.

PVC:n är 1Gi, RWO och `Bound` i gp3-csi. DB har en replika och Recreate så två PostgreSQL-processer inte samtidigt skriver samma data directory via en single-writer claim. Jag skrev fem unika fiktiva rader. Vid första DB-Pod-radering byttes Pod-UID från `a171e4de…` till `a70e767f…`; PVC-UID förblev `a20f5950-57ef-4153-bb57-9096d6c36d4c` och SQL-raderna återstod. H2 tog senare ned både app- och DB-resurser; samma PVC bevarades och en ny POST lades till. Detta testar återhämtning efter Pod-förlust, inte backup vid volym-, konto- eller klusterförlust.

---

### 4. Release, felövningar och återställning

V1 och V2 publicerades publikt med separata digests. V2 visar sin rubrik i browsern. En fungerande V2 Deployment-revision sparades innan en avsiktligt felaktig Docker Hub-tagg sattes endast på `wall-web`. Ny Pod hamnade i `ImagePullBackOff`; Events visade `manifest unknown`. DB och dess volym påverkades inte. `oc rollout undo deployment/wall-web` återställde den fungerande digest-pinnade V2. Route svarade, och efterföljande POST samt SQL-kontroll bekräftade fem sparade rader.

G1 testade ett DB-beroendefel genom fel Service-selector. DB endpoints försvann; redan körande webprocess svarade fortsatt `/health` 200 men `/` gav 503 och readiness blev false. RestartCount låg kvar på noll. Readiness tog bort Podden ur routning men startade inte om processen. Efter selector-reparation återkom endpoint och readiness. G2 ändrade DB_NAME till en databas som inte finns och rullade om webben. `initialize()` kör innan Gunicorn och loggade att databasen saknas; startup-proben såg kort connection refused. G1 hade däremot DB endpoint saknad medan web-servern redan var uppe. Att jämföra endpoints, loggar, health och readiness skiljde hypoteserna åt.

Lösenordsrotationen planerades till högst 60 sekunder. Tät HTTPS-probing under genomförandet såg första 503 till första efterföljande 200 på 23,9 sekunder, och hela sekvensen till klar rollout tog 29,8 sekunder. Totalt registrerades 50 st 503 och därefter 200. Under just denna mätning hittade scriptet inte Secret-filen på relativ sökväg efter att SQL-lösenordet ändrats. Jag korrigerade sökvägen till absolut skyddad fil, applicerade Secret och startade om webben. Felet ökade avbrottet och är medvetet med i analysen. En ny DB-session nekades med gamla uppgifter, den nya klarade `SELECT 1`; efter rollout gick appens GET/POST igen. Den konkreta lärdomen är att verifiera fil och Secret-apply innan rollbytet, ordna kommandona sekventiellt och alltid mäta route-status i stället för att anta noll downtime.

---

### 5. Förvaltning, backup och slutsatser

H2 tog bort och återskapade exakt Deployments `wall-web`, `wall-db`; Services `wall-web`, `wall-db`; Route `wall-web`; NetworkPolicy `wall-db-from-web-only`; HPA `wall-web`; och ConfigMap `wall-web-config`. Secret `wall-db-auth` och PVC `wall-db-data` bevarades. Efter återställning var båda web-Pods redo, PostgreSQL redo, fem tidigare testposter läsbara och en ny POST sparad. Lastgenerator, testklient, tillfällig auth-secret och script-configmap städades. En andra separat tom-PVC-övning gjordes inte; det första klusterinstallationsförloppet skapade däremot DB på ny tom PVC.

Om data ska gå att återställa efter förlust av PVC krävs backup utanför den volymen. Förslaget är schemalagd krypterad `pg_dump -Fc` till en separat skyddad lagringsplats, en backupidentitet med minsta behörighet, checksum/retention/immutability och regelbundet restore-test till isolerad PVC/DB. Ingen sådan backup eller återläsning har testats här. Ett fungerande backupjobb utan övad återläsning visar inte att RPO/RTO uppfylls.

För flera OKD-projekt skulle jag bygga och skanna image en gång, promota oförändrad digest mellan miljöer, versionshantera manifests/Helm och göra ConfigMap, Secret, Route, quota och PVC miljöspecifika. Varje projekt behöver separat minsta privilegierade service account, credentials, network policy och backup-identity. Pipeline ska göra smoke-test före/efter release, databas-migration och rollback planerat, kontrollera drift och ha dokumenterad restoreövning. Här har bara ett tilldelat projekt testats; multi-project-promotion och disaster recovery är förslag.

Underlag: uppgiftens Gist; upstream-källan och commit; OKD 4.22 NetworkPolicy-dokumentation; kursens PostgreSQL image; Podman 6.2.1; oc 4.22.0; PowerShell, curl och Chrome headless för screenshots. Image digests, SQL-rader, probe-svar och screenshots finns i `tester/bevis`. Jonas separata cirka 20 minuters incidentpass är ännu inte bokat eller genomfört. De två självplanerade incidenterna G1/G2 visar en spårbar metod men ersätter inte det lärarledda momentet; rapporten gör därför inga anspråk på den bedömningen.
