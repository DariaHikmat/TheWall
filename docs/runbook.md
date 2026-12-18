# Runbook

OKD 4.22, projektet `student-daria-h-hotmail-com`.

## Installation

1. Imagen byggs och publiceras på Docker Hub. Manifestet använder digesten och inte taggen.
   ```powershell
   podman build --platform linux/amd64 -f app/Containerfile -t docker.io/dariadevops2/the-wall:v2 app
   podman push docker.io/dariadevops2/the-wall:v2
   ```
2. Secreten skapas från filerna i `.secrets`, som inte ligger i Git.
   ```powershell
   oc create secret generic wall-db-auth --from-file=username=.secrets/db-user --from-file=password=.secrets/db-password
   ```
3. Manifestet läggs in.
   ```powershell
   oc project student-daria-h-hotmail-com
   oc apply -f manifests/wall.yaml
   ```
4. Utrullningen är klar när PVC:n är Bound och båda Deployments är färdiga.
   ```powershell
   oc get pvc wall-db-data
   oc rollout status deployment/wall-db --timeout=5m
   oc rollout status deployment/wall-web --timeout=5m
   ```
5. Adressen finns i `oc get route wall-web`. HTTPS ger 200 och HTTP ger 302 till HTTPS.

Lösenord och token ligger aldrig i Git. PVC:n tas inte bort vid en vanlig release.

## Konfiguration

Appen läser ConfigMapen när den startar, så en ändring syns först efter `oc rollout restart deployment/wall-web`.

En ändrad Secret byter inte lösenordet i databasen. Databasen sätter lösenordet från `POSTGRESQL_PASSWORD` varje gång den startar, så Secreten och databasen måste ha samma lösenord.

## Lösenordsbyte

Planerat avbrott var högst 60 sekunder. Det gamla lösenordet sparades först för att kunna gå tillbaka.

```powershell
$pw = [IO.File]::ReadAllText('C:\DevOps\TheWall\.secrets\db-password.next')
"ALTER ROLE walluser WITH PASSWORD '$pw';" | oc exec -i deploy/wall-db -- psql -U postgres -d walldb -v ON_ERROR_STOP=1
oc create secret generic wall-db-auth --from-file=username=C:\DevOps\TheWall\.secrets\db-user --from-file=password=C:\DevOps\TheWall\.secrets\db-password.next --dry-run=client -o yaml | oc apply -f -
oc rollout restart deployment/wall-web
```

Första gången hittades inte filen eftersom sökvägen var relativ, därför står hela sökvägen i kommandona. Bytet tog 29,8 sekunder och sidan gav 503 i 23,9 sekunder. Efteråt nekades det gamla lösenordet och sidan fungerade. Rollback görs på samma sätt med det gamla lösenordet.

## Skalning

`tests/loadtest.py` körs i `tests/load-pod.yaml` och skickar GET till `wall-web`, högst 8 samtidigt i högst 5 minuter. Under testet följde jag `oc get hpa wall-web -w` och `oc adm top pods`, och testpodden togs bort efteråt.

HPA gick från 2 till 3 Poddar och tillbaka. Webben tog slut på CPU först (cirka 493m av 500m) medan databasen låg på cirka 453m av 1 CPU.

## Release och rollback

Bara `wall-web` rullas ut. Om en ny image inte startar syns det i `oc describe pod -l app=wall-web`, och `oc rollout undo deployment/wall-web` går tillbaka till förra versionen.

Testat med en tagg som inte finns. Det gav `ImagePullBackOff` men de gamla Poddarna fortsatte svara, och efter `rollout undo` fungerade allt.

## Felsökning

| Symptom | Trolig orsak |
|---|---|
| Running men inte Ready | readiness slår fel, ofta ingen kontakt med databasen |
| `/health` ger 200 men `/` ger 503 | databasen svarar inte eller `wall-db` saknar endpoints |
| `wall-db` har inga endpoints | selectorn matchar inte Poddens labels |
| `database ... does not exist` i loggen | fel `DB_NAME` eller `DB_HOST` i ConfigMapen |
| ändrad ConfigMap syns inte | webben är inte omstartad |
| `Connection refused` mot databasen | databas-Podden är nere eller PVC:n har problem |
| PVC:n är Pending | StorageClass eller kvot, syns i `oc describe pvc wall-db-data` |
| HPA visar `<unknown>` | ingen mätning än, går över efter en stund |

## Data och backup

Databasen körs i en Pod med Recreate och en RWO-volym på 1Gi. Datan fanns kvar när Podden byttes ut.

En PVC är ingen backup och backup är inte testat. Tanken är att köra `pg_dump` enligt ett schema, spara filen utanför projektet och läsa tillbaka den ibland för att se att den fungerar.
