# Verifieringsprotokoll — The Wall

Projekt: `student-daria-h-hotmail-com` · användare: `daria-h@hotmail.com` · OKD 4.22 · datum: 2026-11-27 (Europe/Stockholm).

Route: <https://wall-web-student-daria-h-hotmail-com.apps.okd.cloud2.se/>. Samtliga lösenord och åtkomsttoken är utelämnade ur bevisen. `V1`–`V10` ligger i `tester/bevis/`; bilderna är skärmbilder från den publika Route-adressen. Status: **verifierad** = praktiskt prov kört; **dokumenterad** = resonemang/runbook; **ej testad** = tydligt förslag eller separat aktivitet som återstår.

| Krav | Test / kommando / förväntat och faktiskt resultat | Utfall och bevis |
|---|---|---|
| A1 | `Containerfile` installerar requirements; `start.sh` kör `initialize()` före Gunicorn på `0.0.0.0:8080`. Tom DB skapades vid första installationen; befintliga tabell/rader klarade DB-Pod-ersättning och H2. | Verifierad: `V1-build.txt`, `V6-persistence.txt`, `V10-recreate.txt`. |
| A2 | Upstream-commit `caa199b60b0218675bc2156f0dff00131d464512`, byggdefinitioner, versionerade paket, Docker Hub-tags/digests och körande Pod imageID. | Verifierad: `V1-build.txt`, `local-build.txt`. V1- och V2-manifest var publikt anonymläsbara (HTTP 200); OKD kör V2-digesten. |
| A3 | `oc get deploy,svc`; web 80→8080 och intern DB TCP 5432. | Verifierad: `V1-build.txt`, `V10-recreate.txt`. |
| A4 | `oc get deploy,hpa`; DB 1 replica/Recreate; HPA web 2–3. | Verifierad: `V1-build.txt`, `V7-scaling.txt`. |
| A5 | Följ README från nytt tomt projekt/PVC; ny första databas initierades. H2 senare återanvände befintlig PVC. | Stegen är reproducerbara och dokumenterade i `README.md`; första tomma volymen verifierades vid installation. En andra isolerad tom-PVC-övning är inte gjord. |
| B1 | `curl https://<route>/` med certifikatverifiering gav 200; HTTP gav 302 till HTTPS; browserbild. | Verifierad: `V2-route.txt`, `V2-route.png`, `V10-after.png`. |
| B2 | Route GET/POST; app visar `DB_HOST=wall-db`; intern Service/DNS. | Verifierad: `V2-route.txt`, `V3-network.txt`, `V10-after.png`. |
| B3 | DB ingress-policy väljer `app=wall-db`, tillåter TCP/5432 från `app=wall-web`. | Verifierad: `V3-network.txt`. |
| B4 | Pod med andra labels läste via `wall-web`; ny socket mot `wall-db:5432`, timeout 3 s, blockerades. | Verifierad: `V3-network.txt`. Test-Pod borttagen. |
| B5 | Förklaring av policy + autentisering och vad projektadministratör kan ändra. | Dokumenterad i README/rapport. RBAC-detaljer kunde inte läsas av kurskontot (list rolebindings gav Forbidden); behörighetsnivåer är därför inte påstådda som direkt verifierade. |
| C1 | ConfigMap `DB_PORT=5432→05432`: gamla Pods behöll gamla process-env; efter rollout nya Pods fick nya värdet; återställning till 5432 och ny rollout. | Verifierad med tider/resultat i `C1-configmap.txt`. `DB_CONFIG` skapas vid Python-import, så en ConfigMap-ändring ensam ändrar inte processen. |
| C2 | `wall-db-auth` mappas till appens `DB_USER/DB_PASSWORD` och DB:ns `POSTGRESQL_USER/PASSWORD`; appkonto skapade `messages`. | Verifierad: `V4-security.txt`, SQL/HTTP i `V1-build.txt` och `V6-persistence.txt`. Secret-data är maskerad. |
| C3 | `oc exec … id -u`, Pod securityContext och container securityContext för web/DB. | Verifierad: UID 1001100000 i OKD; `runAsNonRoot`, `allowPrivilegeEscalation=false`, drop ALL, seccomp RuntimeDefault. `V4-security.txt`. |
| C4 | Planerat lösenordsfönster ≤60 s; ALTER ROLE, Secret-uppdatering och web-rollout. Täta HTTPS-prober. | Verifierad: observerat 23,9 s mellan första 503 och efterföljande 200; hela rotation→rollout 29,8 s. 50 prover 503, sedan 200; återställd inom planens 60 s. Full tidsserie `V5-probe2.csv`, analys `V5-password-rotation.txt`. |
| C5 | Färska DB-sessioner: gamla credential nekades (`password authentication failed`), nya gav `SELECT 1`; web efter rotation kunde läsa/skriva och gamla rader kvar. | Verifierad: `V5-password-rotation.txt`, `V10-recreate.txt`; aktuell appenv gav fresh SQL count=5. Inga hemliga värden i bevis. |
| C6 | Vem som kan läsa/skriva och vad login kräver. | Dokumenterad i README/rapport: alla Route-besökare kan läsa och posta; föreslagen OIDC/session, Secure/HttpOnly/SameSite-cookie, CSRF och behörighetskontroll. Ej implementerad. |
| D1 | PVC `wall-db-data`, 1Gi RWO, gp3-csi, monterad i `/var/lib/pgsql/data`. | Verifierad: `V6-persistence.txt`; PVC Bound med UID `a20f5950-57ef-4153-bb57-9096d6c36d4c`. |
| D2 | Fem unika fiktiva meddelanden via POST; SQL-rader/COUNT. | Verifierad: `V6-persistence.txt`, `V10-recreate.txt`, `V10-after.png`. Fem rader. |
| D3 | Radera DB-Pod, vänta på ersättare; jämför Pod-UID/PVC-UID och SQL. | Verifierad: gammal DB UID `a171e4de…`, ny `a70e767f…`, samma PVC UID och tre ursprungliga rader. H2 gav ytterligare DB-Pod-ersättning med fem rader kvar. `V6-persistence.txt`. |
| D4 | Läs startsidan från båda nya webb-Pods efter H2; båda såg `E2E-…-005`. | Verifierad: `V6-persistence.txt`, `V10-recreate.txt`. |
| D5 | En DB-instans + Recreate + RWO-motivering; backup utanför PVC och återställning. | Motivering och backupförslag i rapport/runbook. Backup/restore har **inte** testats; det framgår tydligt. |
| E1 | Web startup/liveness `/health`; readiness `/` gör SQL. G1 bevisar att health kan vara 200 samtidigt som readiness faller när SQL slutar fungera. | Verifierad: `V4-security.txt`, `V9-incidents.txt`. |
| E2 | DB startup/readiness/liveness använder `pg_isready`; init/uppstart fick tid att bli redo. | Verifierad vid install/H2 och i `V4-security.txt`; DB redo efter PVC-baserad uppstart. |
| E3 | Resursgränser för web/DB/lastpod och Gunicorn 2×2 threads; jämför med `oc adm top`. | Verifierad lastmätning: web nära 500m-limit; DB cirka 440–453m av 1 CPU. Minne var långt från limits. Se `V7-scaling.txt`. |
| E4 | HPA CPU 50%, min 2/max 3; CPU, events, Ready replicas. | Verifierad förlopp 2→3→2; HPA nådde max 3 vid last och gick tillbaka till 2 efteråt. `V7-scaling.txt`. |
| E5 | Service-last, 60 s per runda, concurrency 2 och 8, timeout 5 s, lastpod requests/limits. | Verifierad: `V7-scaling.txt`; samtliga omgångar ≤5 min och ≤8 klienter. Testobjekt borttagna. |
| E6 | Flaskhals och DB-effekt när webskalning ökar. | Observerat: web CPU var först nära 500m-limit; DB steg till ~0,45 CPU. `pg_stat_activity` toppade vid 3 aktiva DB-sessioner i snapshots; 8 klienter gav 8 timeouts/8 853 requests. Upp till 12 samtidiga request-/anslutningsförsök vid tre Pods är teoretiskt (2 workers×2 threads×3), inte uppmätt. `V7-scaling.txt`. |
| F1 | V1 byggd från angiven upstream-källkod, separat publicerad image och digest. | Verifierad: `V1-build.txt`, `local-build.txt`. |
| F2 | Synlig V2-rubrik, source diff, kontrollerad rollout med kvarvarande data. | Verifierad: `V2-route.png`, `V8-release.txt`, `V10-after.png`. |
| F3 | Spara fungerande revision; ogiltig tag endast på `wall-web`; diagnostisera. | Verifierad: ImagePullBackOff/`manifest unknown`; DB lämnades orörd. `V8-release.txt`. |
| F4 | `oc rollout undo`, HTTPS/read/write och data efter rollback. | Verifierad: rollback till pinnad V2, route 200; efterföljande E2E-005 POST och fem SQL-rader. `V8-release.txt`, `V10-recreate.txt`. |
| G1 | Service-selector fel; `/health`, startsida 503/readiness, restartCount; reparera. | Verifierad: Endpoint saknades, lokal health 200, DB-anrop 503, restartCount 0; Endpoint/beredskap återkom. `V9-incidents.txt`. |
| G2 | `DB_NAME` ogiltigt + web-omstart; initlogg; återställning och läs/skriv. | Verifierad: `initialize()` loggade saknad databas före Gunicorn; ConfigMap återställd, rollout klar, route 200 och senare POST fungerade. `V9-incidents.txt`. |
| H1 | Runbook för build/install, verify, lösenordsbyte, felsökning, rollback, data-preserving start. | Levererad: `drift/runbook.md`. Lärarens separat bokade incidentpass är ännu inte genomfört. |
| H2 | Exakt borttagna/återskapade objekt; bevara Secret/PVC; före/efterbild. | Verifierad: två Deployments, två Services, Route, NetworkPolicy, HPA, ConfigMap `wall-web-config`; Secret/PVC bevarades. `V10-recreate.txt`, `V10-before.png`, `V10-after.png`. |
| H3 | Gamla rader kvar och ny POST efter recreate; separat tom PVC. | Verifierad med fem kvarvarande rader och POST 302/SQL count 5. Separat extra tom PVC-övning är endast beskriven, inte körd. `V10-recreate.txt`. |
| H4 | Lämna app fungerande; Route; rensa last/client/fel. | Verifierad: Route 200, två webb-Pods + DB ready; inga last-/klient-Pods, `wall-load-script` borttagen, ingen felimage kvar. `V10-recreate.txt`, `V10-after.png`. |

## V1–V10 bevisindex

- `V1-build.txt`: upstream-hashar, publika images/digests, OKD imageID och resurser.
- `V2-route.txt` / `V2-route.png`: TLS, redirect, POST/GET och första fake-meddelanden.
- `V3-network.txt`: DNS/Service och policyprov.
- `V4-security.txt`: Secret-referenser, UID, securityContext, probes.
- `V5-password-rotation.txt` / `V5-probe2.csv`: gammalt/nytt auth-prov, mätt rotation och svarskoder.
- `V6-persistence.txt` / `V6-persistence.png`: DB-Pod byte, PVC-identitet och meddelanden.
- `V7-scaling.txt`: stegvis last, CPU/DB/HPA och 2→3→2.
- `V8-release.txt`: V1/V2, felimage och rollback.
- `V9-incidents.txt`: G1/G2 diagnos och återställning.
- `V10-recreate.txt` / `V10-before.png` / `V10-after.png`: objektinventering och H2/H3/H4.

Supplement: `V11-current-wall.png` är en ny skärmbild från den fungerande live-Route den 2026-11-28. Posten “Hala Madrid” skickades via formuläret; POST gav 302 och `/health` gav 200. Bilden är ett aktuellt sidoläge, inte en ersättning för de tidsatta V1–V10-testbevisen.

## Efterlämnad separat aktivitet

Uppgiften kräver även ett cirka 20 minuters lärarlett incidentpass med Jonas. Det passet måste bokas och genomföras med läraren; det ingår därför inte i dessa körda tester och får inte redovisas som gjort. Incidentloggen och rapporten har en plats för resultatet.
