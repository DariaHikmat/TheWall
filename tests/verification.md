# Tester

Projekt `student-daria-h-hotmail-com` i OKD 4.22. Testerna kördes den 27 november 2026 och klustret kontrollerades igen den 17 december.

Adress: <https://wall-web-student-daria-h-hotmail-com.apps.okd.cloud2.se/>

Skärmbilder från testerna finns i `tests/bevis`.

| Krav | Test | Resultat |
|---|---|---|
| A1 | `start.sh` kör `initialize()` före Gunicorn | Tabellen skapades vid första starten |
| A2 | Imagen byggd och publicerad på Docker Hub | V1 och V2 går att hämta, webben kör V2:s digest |
| A3 | `oc get deploy,svc` | Webb på 80 till 8080, databas på 5432 |
| A4 | `oc get deploy,hpa` | Databas 1 Pod med Recreate, webb 2 till 3 Poddar |
| A5 | Installation i tomt projekt | Fungerade, stegen finns i `docs/runbook.md` |
| B1 | `curl` mot HTTPS och HTTP | 200 och 302 till HTTPS |
| B2 | Läsning och skrivning via Routen | Fungerar |
| B3 | NetworkPolicy för databasen | Bara `app=wall-web` når port 5432 |
| B4 | Testpod med andra labels | Nådde webben men fick timeout mot databasen |
| C1 | Ändrade `DB_PORT` i ConfigMapen | Nytt värde först efter omstart |
| C2 | Secret till webb och databas | Appkontot kunde skapa tabellen |
| C3 | Användare i Poddarna | UID 1001100000, inte root |
| C4 | Lösenordsbyte | Klart på 29,8 sekunder, 503 i 23,9 sekunder |
| C5 | Gammalt och nytt lösenord | Gamla nekades, nya fungerade |
| D1 | PVC `wall-db-data` | 1Gi, RWO, Bound |
| D2 | Nya meddelanden | Raderna syns i databasen |
| D3 | Databas-Podden raderad | Ny Pod, samma PVC, datan kvar |
| D4 | Läsning från båda webb-Poddarna | Samma meddelanden |
| D5 | Backup | Inte testat, bara förslag |
| E1 | Probes för webben | `/health` kan ge 200 när `/` ger 503 |
| E2 | Probes för databasen | `pg_isready` fungerar |
| E3 | Resurser under last | Webben nära 500m, databasen cirka 450m |
| E4 | HPA | Gick från 2 till 3 och tillbaka till 2 |
| E5 | Lasttest | 2 och sedan 8 klienter i 60 sekunder |
| E6 | Flaskhals | Webbens CPU tog slut först |
| F1 | V1 | Publicerad med egen digest |
| F2 | V2 med ny rubrik | Rubriken syntes, datan kvar |
| F3 | Tagg som inte finns | `ImagePullBackOff`, gamla Poddar svarade |
| F4 | `oc rollout undo` | Tillbaka på V2, allt fungerade |
| G1 | Fel selector | Se `docs/incidents.md` |
| G2 | Fel databasnamn | Se `docs/incidents.md` |
| H1 | Runbook | `docs/runbook.md` |
| H2 | Allt utom PVC och Secret borttaget och återskapat | Datan fanns kvar |
| H3 | Nytt meddelande efter H2 | Sparades |
| H4 | Städning efter testerna | Inga testpoddar kvar, sidan ger 200 |

Kontrollen den 17 december visade att allt fortfarande stämde, och att databasen hade varit nere 3 till 13 december (se `docs/incidents.md`).
