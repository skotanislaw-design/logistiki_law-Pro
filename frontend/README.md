# Frontend — Nomos One

React 19 + Vite + Tailwind + shadcn/ui. Η μετάβαση από Create React App έγινε επειδή το CRA δεν
συντηρείται πλέον (βλ. `docs/AUDIT.md`).

## Εντολές

```bash
yarn install
yarn start      # dev server στο http://localhost:3000 (το CORS του backend τη δέχεται)
yarn test       # vitest (μία εκτέλεση)
yarn build      # παραγωγή στο build/ — αυτό σερβίρει το nginx
yarn preview    # τοπικός έλεγχος του build/
```

## Ρυθμίσεις

- **`REACT_APP_BACKEND_URL`**: διεύθυνση του backend. Κενή (ή αδιόριστη) σημαίνει ίδιο origin, όπου το
  nginx προωθεί το `/api`. Το όνομα έμεινε ίδιο με το CRA ώστε να μην αλλάξουν το `docker-compose.yml`
  και το CI· το `vite.config.mjs` το περνά στον κώδικα ως `process.env.REACT_APP_BACKEND_URL`.
- Το alias `@/` δείχνει στο `src/` (`vite.config.mjs`, και `jsconfig.json` για τον editor).
- Αρχεία που περιέχουν JSX πρέπει να έχουν κατάληξη `.jsx` (το Vite δεν μετατρέπει JSX σε `.js`).

## Γνωστό

Δεν υπάρχει πλέον linter στο build: το CRA έτρεχε ESLint ενσωματωμένα. Το `eslint` και τα plugins
παραμένουν στα `devDependencies`, χωρίς αρχείο ρυθμίσεων.
