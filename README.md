# KARMA – The Card Game · v1.1.0 RC2

Šis bandomasis pilnas serverio paketas sujungia v1.0.29 serverį su patvirtintu v1.1.0 RC1 WEB žaidimu. Jis nėra galutinis leidimas. RC2 papildomai sinchronizuoja serverio prekių katalogą, prizus ir skrynių atlygį.

## Paleidimas kompiuteryje

Patikrinta su Python 3.12. Išskleistame projekto aplanke paleisk šias komandas.

```sh
python -m pip install -r requirements.txt
python app.py
```

Naršyklėje atidaryk [žaidimą](http://127.0.0.1:8765/). Serverio būsena matoma [patikros puslapyje](http://127.0.0.1:8765/health). Tiek `version`, tiek `build` turi rodyti `1.1.0-rc2`. Patikrink ir `accounts` bei `ranked` reikšmes. Jos turi būti `true`, kai duomenų bazė veikia.

## Atnaujinimas

1. Prieš atnaujindamas veikiantį serverį išsaugok SQLite atsarginę kopiją. Išlaikyk esamą `KARMA_RANK_DB` kelią ir nuolatinį diską. ZIP faile nėra žaidėjų duomenų. Ši versija nekeičia duomenų bazės schemos.
2. Pasirink laiką, kai niekas nežaidžia. Kambariai ir paieškos eilė laikomi vieno serverio proceso atmintyje. Perkrovus procesą vykstančios partijos nutrūks. Paskyrų nebaigtų partijų rezervuotus įnašus serveris grąžina paleidimo metu.
3. Naudok vieną serverio procesą. Į projekto šaknį perkelk pilno paketo failus kartu su visu `public` aplanku. Diegimo komanda yra `python -m pip install -r requirements.txt`, paleidimo komanda yra `python app.py`. Programa skaito `PORT` iš aplinkos.
4. Patikrink `/health`. Pirmiausia patikrink serverio versiją, tada atnaujink atskirą statinį puslapį, jei tokį naudoji. Atnaujinus programėlę uždaryk senus žaidimo skirtukus ir atidaryk žaidimą iš naujo.
5. Dviem telefonais išbandyk prisijungimą, privatų kambarį, trumpą ryšio pertrūkį, revanšą ir vieną „Ranked“ partiją. Žaidimuose su įnašu patikrink balansą po išėjimo ir prisijungimo iš naujo.

## Kurią versiją naudoti

- **FULL SERVER** pateikia svetainę ir API tuo pačiu adresu. Šią versiją naudok prisijungimui, paskyroms, draugams ir serveryje saugomam progresui. Slapukų sesijos susietos su serverio adresu.
- **WEB** tinka statiniam svečio režimo bandymui. Išskleidus ZIP, `index.html` turi būti svetainės šaknyje. `karma-config.js` naudoja `https://karma-social.onrender.com`. Jei turi kitą serverį, pakeisk adresą ir `build_web.py`.
- WEB režime įjungtos ankstesnės vietinio bandymo funkcijos. Serverio svetainėje svečio skrynių progresas atskiras, vietinis; prisijungus prie paskyros skrynias atidaro serveris. Svečio duomenys saugomi naršyklėje ir automatiškai neperkeliami į paskyrą. Tikri mokėjimai ir realių reklamų išmokos neįjungti.
- Įdiegiamai programėlei reikia HTTPS ir pirmo sėkmingo failų įkėlimo. Be interneto galima žaisti vietoje. Paskyroms, draugams ir internetinėms partijoms reikia ryšio.

## RC2 veikimo ribos

- Klasika: 2–4 žaidėjų internetinės partijos, vieši ir privatūs kambariai, Ranked, paskyros ir klasikinės partijos su botais palaikomos serveriu.
- DUO, EXPRESS, CHAOS, ADVENTURE, SHOWDOWN, KNOCKOUT veikia kaip patvirtinto RC1 svečio režimai. Jie dar nėra serverio autoritetingi; prisijungus į paskyrą jie neįjungti. Internetinio režimo mygtukai sąmoningai neaktyvūs. Nėra netikrų serverinių apdovanojimų.
- Skrynių progresas paskyroms nuo RC2 skaičiuojamas tik už serverio užbaigtas nemokamas klasikines partijas prieš botus. Svečio progresas ir inventorius neperkeliami į paskyras. Skrynių atsiėmimas nemokamas. Tikri mokėjimai ir reklamos neįjungti.
- 53 parduotuvės prekės, 8 išskirtiniai skrynių daiktai, išlaikyta 30 % dviejų dienos pasiūlymų rotacija.
- Paskyros, SQLite schema ir dabartinės API išlaikytos. Prieš diegiant padaryti DB atsarginę kopiją; ZIP tikrai nėra produkcinės DB. Jokio esamo diegimo automatiškai nepakeista.

## Render diegimo nustatymai

Esama paslauga `Karma-social`, repo `s2wt4svzf8-debug/Karma-social`, šaka `main`. Išskleisk FULL SERVER ZIP ir į GitHub projekto šaknį įkelk failus, ne ZIP failą. Šaknyje turi matytis `app.py`, `requirements.txt` ir `public/`. Render Web Service: Python; Root Directory tuščias; Build Command `pip install -r requirements.txt`; Start Command `python app.py`; Health Check Path `/health`. Render suteikia `PORT` automatiškai. Nenaudok numatytos `gunicorn your_application.wsgi` komandos – tai ne WSGI serveris. Išlaikyk vieną procesą, esamą DB kelią ir nuolatinę duomenų saugyklą. Jei nuolatinė saugykla dar nesukonfigūruota, šį diegimą naudok tik bandomiesiems duomenims.

Po sėkmingo diegimo atidaryk `https://karma-social.onrender.com/health`, patikrink `version` ir `build`: `1.1.0-rc2`. Žaidimą testuok `https://karma-social.onrender.com/`.

## Serverio parinktys

| Kintamasis | Paskirtis |
| --- | --- |
| `KARMA_RANK_DB` | SQLite failo kelias nuolatiniame diske |
| `KARMA_PUBLIC_URL` | Viešas serverio adresas su HTTPS |
| `KARMA_ALLOWED_ORIGINS` | Kableliais atskirti leidžiami papildomų svetainių adresai su protokolu |
| `KARMA_REQUIRE_RANKED_ACCOUNT` | Reikšmė `1` leidžia „Ranked“ tik prisijungus. Paliktas ankstesnis numatytasis svečių režimas |
| `KARMA_ADMIN_IDS` | Administratorių KARMA ID be grotelių ženklo, atskirti kableliais. Nustatyk tik serveryje |
| `KARMA_SUPABASE_URL`, `KARMA_SUPABASE_ANON_KEY`, `KARMA_OAUTH_PROVIDERS` | Pasirenkama išorinio prisijungimo konfigūracija. „Google“ ir „Apple“ paskyros gyvai nebandytos |
| `KARMA_REWARD_AD_MODE` | Numatytoji reikšmė `off`. Režimai `demo` ir `google-test` skirti bandymams |

## Testai ir WEB paketo kūrimas

Testams reikia „Node.js“ ir „Chromium“. Veikiančiam serveriui užtenka `requirements.txt`. Patikros naudoja vietines laikinas duomenų bazes ir nesijungia prie veikiančio žaidimo serverio.

```sh
python -m pip install -r requirements-test.txt
python -m playwright install chromium
python run_checks.py
python build_web.py
```

Pasirinktinį naršyklės failo kelią nurodo `KARMA_CHROMIUM`. Nesant šio kintamojo, testai ieško įdiegtos `chromium` programos arba naudoja „Playwright“ naršyklę. Sugeneruotą WEB paketą įkelk į statinę svetainę atskirai nuo serverio kodo.

## Kur keisti žaidimą

- `public/game.js` valdo vietinę partiją, profilį ir parduotuvę. `public/rules.js` tikrina leidžiamus kliento ėjimus.
- `public/online.js` valdo internetinio stalo rodymą, paiešką ir grįžimą į partiją. `app.py` priima ir patikrina veiksmus, valdo laikmačius, kambarius bei reitingus.
- `public/card-experience.js` išdėsto ir dalija kortas. `public/gesture.js` atpažįsta tempimą. `public/experience.js` valdo garsus ir vibraciją.
- `accounts.py`, `social.py`, `competitive.py`, `seasons.py`, `karma_pass.py`, `redeem.py` ir `rewards.py` tvarko paskyrų, varžybų ir atlygių duomenis.
- Pridėdamas naują svetainės failą atnaujink leidžiamų failų sąrašą `app.py` ir talpyklą `public/sw.js`. Keičiant versiją kartu atnaujink HTML, kliento, serverio ir talpyklos versijų žymas.
