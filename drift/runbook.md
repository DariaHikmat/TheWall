# Drift-runbook — The Wall

Gäller OKD 4.22 och projektet `student-daria-h-hotmail-com`. Läs projekt och identitet först. Kör bara med avsedd kubeconfig/context.

## Bygg och installera

1. Bygg V2 från projektroten: `podman build --platform linux/amd64 -f app/Containerfile -t docker.io/dariadevops2/the-wall:v2 app`; publicera med `podman push`. Använd digest i Deployment.
2. Skapa `wall-db-auth` från skyddade lokala filer utanför Git (`username=walluser`, slumpat lösenord). `oc create secret generic wall-db-auth --from-file=username=.secrets/db-user --from-file=password=.secrets/db-password`.
3. `oc project student-daria-h-hotmail-com`; `oc apply -f manifests/wall.yaml`.
4. Vänta på `oc get pvc wall-db-data` → Bound, `oc rollout status deployment/wall-db --timeout=5m`, `oc rollout status deployment/wall-web --timeout=5m`, två Ready web Pods och en Ready DB Pod.
5. `oc get route wall-web -o wide`; `curl.exe -sS -o NUL -w '%{http_code}' https://<host>/` ska ge 200. HTTP ska ge 302 till HTTPS. Gör ett fiktivt POST, följ 302 och kontrollera SQL `SELECT id,author,message FROM messages ORDER BY id`.

Lösenord, token och kubeconfig får inte skrivas i terminaltranskript/evidens/Git. PVC är beständig arbetsdata. Upprepad manifest-apply bevarar claim och Secret; ta inte bort claim vid ordinarie release. Ny tom-volym-verifiering ska göras i isolerad miljö.

## ConfigMap och Secret

ConfigMap-värden injiceras som miljövariabler vid Pod-skapande. `app.py` läser dem när Python importerar modulen. Ändra `wall-web-config`, kör `oc rollout restart deployment/wall-web`, invänta rollout och kontrollera nya Pod-env samt `GET /`. Befintlig process ändrar inte importerad `DB_CONFIG` när ConfigMap ändras.

Secretuppdatering ändrar inte PostgreSQL-rollens redan lagrade lösenord. Vid lösenordsrotation måste rollens credential och Secret matcha innan nya webbprocesser startas. PostgreSQL-imagevariabeln `POSTGRESQL_PASSWORD` gäller första DB-initiering; ändra lösenordet på en befintlig databas med SQL, inte genom att starta om DB-Podden.

## Lösenordsbyte och återgång

Planera max 60 sekunder, annonsera kort skrivpaus och behåll den gamla credentialfilen skyddad för återgång. Använd ett starkt slumpat URL-säkert lösenord, spara det skyddat i fil och kontrollera filens existens innan SQL-steget. Metoden nedan skickar SQL på stdin; den skriver inte lösenordet i kommandorad eller evidens:

```powershell
$pw = [IO.File]::ReadAllText('.secrets/db-password.next')
$sql = "ALTER ROLE walluser WITH PASSWORD '$pw';"
$sql | oc exec -i deploy/wall-db -- psql -U postgres -d walldb -v ON_ERROR_STOP=1
oc create secret generic wall-db-auth --from-file=username=C:\DevOps\TheWall\.secrets\db-user --from-file=password=C:\DevOps\TheWall\.secrets\db-password.next --dry-run=client -o yaml | oc apply -f -
oc rollout restart deployment/wall-web
oc rollout status deployment/wall-web --timeout=2m
```

Använd faktiska absoluta sökvägar för Secret-filerna och verifiera att Secret-apply lyckades före rollout. I det uppmätta klusterbytet gav första relativa sökvägen fel; den korrigerades till absolut sökväg. HTTPS-prober såg 23,9 s mellan första 503 och första efterföljande 200, 29,8 s från rollbyte till full rollout, inom 60 s. Håll samma gräns och mät live statusar; rapportera 503 som nedtid.

Verifiera med helt nya DB-sessioner att gammalt lösenord nekas och nytt godtas (`SELECT 1`), sedan route GET, fiktiv POST, SQL SELECT och antal tidigare rader. Återgång: kör `ALTER ROLE` med skyddad föregående credential, applicera exakt matchande Secret-fil och starta om endast webben. Bekräfta `/`, POST och tidigare rader.

## Skalning och resurser

Lastgeneratorn i `tester/lastgenerator.py` kör GET via `wall-web`, högst 8 samtidiga anrop, timeout högst 5 s och högst 5 min per omgång. `tester/load-pod.yaml` har request 100m/64Mi och limit 250m/128Mi. Börja med concurrency 2 och öka gradvis. Följ `oc get hpa wall-web -w`, `oc adm top pods`, readiness, event och `pg_stat_activity`; radera testpod/ConfigMap efteråt.

Observerat i kursklustret: HPA 2→3→2; vid 8 klienter web CPU nådde ~493m/500m limit och HPA ~418% av 100m request. DB nådde ~453m/1 CPU; snapshots visade högst 3 aktiva sessioner. Flask öppnar per request anslutning; två workers × två threads × tre Pods ger högst 12 samtidiga requests teoretiskt. Mät DB CPU, active/idle connection count, memory, I/O och latency innan HPA-max höjs. Dessa 60 s-körningar är inte produktionskapacitetstest.

## Release och rollback

Tagga V1/V2 separat, kontrollera source diff och digest, och rulla endast `wall-web`. Spara `oc rollout history deployment/wall-web`. Kontrollera nya imageID, readiness, route och data. Om ny image fastnar: `oc describe pod`, `oc get events`, verifiera repository/tag/digest och pull-fel. Återgå med `oc rollout undo deployment/wall-web`; invänta Ready och gör GET + POST + SQL-kontroll. Rollback V2 har körts; ogiltig Docker Hub-tagg gav `ImagePullBackOff`/`manifest unknown` medan gamla repliker svarade.

## Felsökning/probes

- Pod ej Ready men Running: kontrollera readiness, Service endpoints och DB-anrop. Readiness tar bort Pod från routning, den startar inte om processen.
- `/health` 200 men `/` 503: app-processen lever men SQL-beroendet fallerar. Inspektera DB Service selector, Endpoints, DB Pod/pg_isready, Secret och app-loggar.
- DB Service saknar Endpoints: jämför `oc get svc wall-db -o yaml` selector med DB Pod-labels. G1 har testats och reparerats.
- Startprobe connection refused + loggar `database … does not exist`: `initialize()` har inte nått Gunicorn; verifiera ConfigMap DB_NAME/DB_HOST och PostgreSQL-databasen. G2 har testats och reparerats.
- ConfigMap ändrad men appvärde gammalt: värdet är env/importerat; rulla om webben.
- PVC pending: `oc describe pvc wall-db-data`, StorageClass, kvot och event.
- HPA `<unknown>`: metrics API saknar färsk mätning, ofta direkt efter ny Pod. Vänta på metrics och kontrollera request/Pod readiness.

## Dataöverlevnad, backup och fler projekt

DB är en replika med Recreate och RWO 1Gi: den undviker samtidiga DB-processer mot samma datadirectory men ger inte HA. Testat: DB-Pod raderades, ny Pod med annan UID monterade samma PVC UID och raderna överlevde; H2 tog ner/återskapade Deployments med samma PVC/Secret.

PVC är inte backup. **Inte testat:** backup/restore. Förslag: schemalagd `pg_dump -Fc` från DB, kryptera före överföring till separat konto/projekt/objektlagring, least-privilege backup identity, retention/immutability, checksum och regelbundna återläsningar till isolerad DB/PVC med SQL- och apptest. Sätt RPO/RTO utifrån verksamhetskrav.

För flera projekt: bygg/testa en image en gång och promotera digest via miljöer; versionera manifest/Helm med miljöspecifika ConfigMap/Route/resurser; skapa unik Secret och PVC per projekt; least-privilege service accounts/RBAC, quotas, NetworkPolicy, route/cert och backup-identity per projekt. Lägg till migrationsordning, smoke tests, rollback-plan, driftkontroll och restore-test. **Testat här:** ett tilldelat projekt, en Route, en PVC samt upprepbar H2 recreate; multi-project rollout/backup är förslag.

Ansvar i denna kursmodell: appägare hanterar källkod, image, schema/migration, apphemligheter, test och restoreplan; plattform ansvarar för OKD/noder, ingress, storage class och klusterövervakning. Bekräfta ansvar med faktisk tjänsteägare innan produktion.
