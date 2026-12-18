# Incidenter

Projekt `student-daria-h-hotmail-com`. Fel 1 och 2 lade jag in själv den 27 november för att öva, och båda lagades direkt.

## 1. Fel selector på databasens Service

Cirka 18:34 den 27 november.

Jag ändrade selectorn på `wall-db` till `app=wall-db-typo`. Servicen fick inga endpoints. `/health` gav 200 men `/` gav 503, och webben blev inte Ready men startades inte om.

Felet syntes på att endpoints var tomma fast både webben och databasen körde. Jag satte tillbaka `app=wall-db` och allt fungerade igen.

Lärdom: selectors och labels behöver stämma innan en ändring går ut.

## 2. Fel databasnamn

Cirka 18:35 den 27 november.

Jag ändrade `DB_NAME` till `wall-missing-for-test` och startade om webben. Loggen visade `database "wall-missing-for-test" does not exist` och Gunicorn startade aldrig, så Podden blev inte Ready.

Jag satte tillbaka `DB_NAME=walldb`, startade om och sidan gav 200 igen med alla meddelanden kvar.

Lärdom: loggen och readiness visar direkt om en ändring i konfigurationen gick fel.

## 3. Databasen nere 3 till 13 december

Upptäcktes i efterhand den 17 december. Tider i UTC.

Databasen stoppades normalt den 3 december 20:49 och startade igen den 13 december 13:14. Webben loggade 7 373 databasfel men startades aldrig om. Loggen visar ett rent stopp, så det var troligen underhåll av en nod. Den exakta orsaken går inte att se eftersom gamla Events var borta.

Databasen kom tillbaka själv och alla meddelanden fanns kvar.

Lärdom: utan larm när sidan ger 503 märker ingen att något är fel.

## 4. Lösenordsbytet

Vid bytet ändrades lösenordet i databasen men skriptet hittade inte filen till den nya Secreten eftersom sökvägen var relativ. Sidan gav 503 tills jag använde hela sökvägen och startade om webben.

Sidan var nere i 23,9 sekunder och hela bytet tog 29,8 sekunder, under målet på 60 sekunder.

Lärdom: filerna borde ha kontrollerats innan `ALTER ROLE` kördes.
