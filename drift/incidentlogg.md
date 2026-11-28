# Incidentlogg — The Wall

Datum 2026-11-27, projekt `student-daria-h-hotmail-com`. Kurslösenord/åtkomsttoken finns inte i loggen. Incidenterna G1/G2 var kontrollerade felinjektioner; de återställdes innan nästa test.

## G1 — DB Service väljer fel labels

- **Tid:** cirka 18:34 Europe/Stockholm; Kubernetes Events har readiness 503 runt 17:34:27Z.
- **Symptom/föredata:** DB-Pod Running, befintlig webbprocess; DB-Service selector `app=wall-db`; Endpoints innehöll DB Pod. Hypotes: Service-selector mismatch, inte processkrasch.
- **Åtgärd/test:** satt tillfälligt selector `app=wall-db-typo`. Endpoints blev tomma. Inifrån befintlig web-Pod gav `/health` HTTP 200 medan `/` gav HTTP 503. Readiness blev false; restartCount låg kvar på 0.
- **Skiljande bevis:** endpoint-lista tom; pod-to-local health svarar men DB-frågan returnerar 503; container fortsätter köra. Det skiljer readiness/traffic removal från liveness-driven restart.
- **Återställning:** selector tillbaka till `app=wall-db`; Endpoint återkom, readiness grön och Route fungerade. Full utskrift: `tester/bevis/V9-incidents.txt`.
- **Förebyggande:** validera selector och label i review; alerta på saknad DB Endpoint och readiness.

## G2 — fel `DB_NAME`

- **Tid:** cirka 18:35 Europe/Stockholm; Events visar felkonfigurerad start och efterföljande rollout vid 17:35Z.
- **Symptom/föredata:** ConfigMap `DB_NAME=walldb`, DB Service hade endpoint och databasen innehöll meddelanden.
- **Hypoteser:** G1 skulle ge Service utan endpoints och redan startad process kan ge `/health` 200. G2 förväntades nå databasservern men få `database does not exist`; `initialize()` kör före Gunicorn, så servern kan saknas under initiering.
- **Test:** ändrade endast ConfigMap till `wall-missing-for-test`, rullade om webben. `start.sh` loggade `database "wall-missing-for-test" does not exist` på försök 2–7; ny Pod var inte Ready och startup-proben såg tillfälligt connection refused. DB Service endpoint låg kvar.
- **Återställning/verifiering:** `DB_NAME=walldb`, ny rollout, Route 200; efterföljande GET/POST/SQL fungerade och gamla rader fanns kvar.
- **Förebyggande:** kontrollera DB_NAME mot faktisk DB och verifiera loggar/readiness efter konfigurationsändring.
- **Bevis:** `tester/bevis/V9-incidents.txt`.

## Lösenordsrotation: verifieringsfynd

Under den tätprovade rotationen ändrades PostgreSQL-rollens lösenord, men skriptets relativa Secret-filsökväg gick inte att hitta från dess arbetskatalog. Webprocesser kunde då inte autentisera och prob fick 503. Felet rättades genom explicita absoluta skyddade filsökvägar och kontrollerat Secret-apply + rollout. Mätt outage 23,9 s, full rollout 29,8 s, 50 st 503-prover inom planerade 60 s. Förebyggande: verifiera filer/Secret-apply innan ALTER ROLE, kör en enda ordnad sekvens och ha föregående credential i skyddad fil. Se `V5-password-rotation.txt` och `V5-probe2.csv`.
