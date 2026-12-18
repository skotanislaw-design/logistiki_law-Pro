# Δοκιμαστικό περιβάλλον (staging)

Ένα ξεχωριστό αντίγραφο της εφαρμογής με ψεύτικα δεδομένα, για να δοκιμάζεται μια αλλαγή πριν
φτάσει στην παραγωγή. Ορίζεται στο `docker-compose.staging.yml`.

## Τι είναι και τι δεν είναι

| | Δοκιμαστικό | Παραγωγή |
|---|---|---|
| Βάση, αρχεία, δίκτυο | δικά του (project `nomos-staging`) | δικά της |
| myDATA | **προσομοίωση** (`MYDATA_MOCK=1`): τίποτα δεν πάει στην ΑΑΔΕ | πραγματική |
| Autopilot / worker | ανενεργός | ενεργός |
| Emails, Stripe, AI | χωρίς κλειδιά: δεν στέλνεται και δεν χρεώνεται τίποτα | ανάλογα με τις ρυθμίσεις |
| Πρόσβαση | μόνο από τον ίδιο υπολογιστή (`127.0.0.1`) | δημόσια |

Μπορεί να τρέχει στον ίδιο server με την παραγωγή χωρίς να συγκρούεται.

> Μη βάλετε στο δοκιμαστικό πραγματικά κλειδιά (ΑΑΔΕ, SMTP, Stripe) ούτε πραγματικά δεδομένα
> πελατών. Η προσομοίωση myDATA δεν αποδεικνύει ότι η διαβίβαση θα γίνει δεκτή από την ΑΑΔΕ·
> γι' αυτό υπάρχει το `backend/scripts/verify_mydata_sandbox.py` με το δοκιμαστικό περιβάλλον της ΑΑΔΕ.

## Εκκίνηση

```bash
cp .env.staging.example .env.staging
docker compose -f docker-compose.staging.yml --env-file .env.staging up -d --build
```

Ανοίξτε **http://localhost:8081** και συνδεθείτε με `ADMIN_EMAIL` / `ADMIN_PASSWORD` από το
`.env.staging` (προεπιλογή: `admin@staging.example.com` / `Staging-Test-2026!`).

### Απομακρυσμένος server

Τα cookies σύνδεσης είναι `Secure`: ένας browser τα απορρίπτει σε απλό `http://` εκτός από το
`localhost`, και το login αποτυγχάνει. Για server, ανοίξτε tunnel και χρησιμοποιήστε το `localhost`:

```bash
ssh -L 8081:localhost:8081 χρήστης@server
# και μετά, στον δικό σας υπολογιστή: http://localhost:8081
```

(Εναλλακτικά, βάλτε το πίσω από HTTPS και ορίστε `PUBLIC_URL=https://...` στο `.env.staging`.
Το `PUBLIC_URL` ενσωματώνεται στο frontend κατά το build, οπότε αλλαγή του θέλει νέο `--build`.)

## Τι να δοκιμάσετε

1. **Login** — σύνδεση και μετά refresh: παραμένετε συνδεδεμένοι.
2. **Dashboard** — εμφανίζεται κανονικά, χωρίς κενή οθόνη.
3. **Τιμολόγιο** — δημιουργήστε δοκιμαστικό πελάτη και ένα τιμολόγιο, αποθηκεύστε το, κατεβάστε το PDF.

Αν κάτι δεν δουλεύει: `docker compose -f docker-compose.staging.yml --env-file .env.staging logs backend`.

## Σταμάτημα και καθάρισμα

```bash
# Σταμάτημα (κρατά τα δεδομένα)
docker compose -f docker-compose.staging.yml --env-file .env.staging stop

# Πλήρης διαγραφή, μαζί με βάση και αρχεία — ξεκινάτε από την αρχή
docker compose -f docker-compose.staging.yml --env-file .env.staging down -v
```
