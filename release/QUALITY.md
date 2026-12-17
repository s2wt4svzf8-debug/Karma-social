# KARMA kokybės patikros

Prieš leidimą tikriname visus žaidimo režimus, atsiskaitymą po partijos, nutrūkusį ryšį ir animacijų eigą telefono dydžio ekrane. Tikslas yra sklandus žaidimas be strigimų, dingusių kortų ir pakartotinių atlygių.

## Pakartojami bandymai

Naudok atskirą surinktą projekto kopiją su Python 3.12 ir vietiniu Chromium. Testai naudoja laikinas SQLite duomenų bazes. Nenaudok veikiančio serverio paskyrų ar duomenų bazės. Vykdyk iš projekto šaknies.

```sh
export PYTHONPATH=.
python release/audit_152.py
python release/test_152.py
python release/test_150.py
python release/load_152.py 50
for test in browser_142 browser_143 browser_144 browser_sync_150 browser_150 browser_151 browser_152 panels_152
do
    python "release/$test.py" || exit 1
done
```

Žaidimo simuliatorius patikrina 1 000 partijų, 52 kortų unikalumą kiekviename ėjime ir galutinę vietų eilę. Apkrovos testas matuoja vieną ėjimą kiekviename iš 50 vietinių kambarių. Rezultatus lygink vienodomis sąlygomis. Telefono ryšio ir PostgreSQL delsą matuok atskirai.

Naršyklės testai apima dalijimą, kortos tempimą, slapto atvertimo ir paėmimo eilę, ryšio praradimą, apdovanojimus, administratoriaus teises ir meniu. Parduotuvę atidaryk apatinėje juostoje. Senesni prototipo testai, kurie spaudžia paslėptą #karmaShop, dabartinės navigacijos nepatikrina.

## Po leidimo

Patikrink /health, leidimo numerį ir meniu. Tikrame telefone pakartok dalijimą, metimą, trejeto veiksmą, paėmimą ir grįžimą iš fono. Patikrink ir du atskirus įrenginius vienoje partijoje. Atskirai nurodyk, kas patikrinta realiame įrenginyje.

Serverio žurnale ieškok „KARMA quality“. script ir promise žymi naršyklės klaidas, asset – vietinio failo įkėlimo klaidą, move_wait – užsitęsusį ėjimo patvirtinimą, reconnect – nepavykusį ryšio atkūrimą, loop – serverio ciklo vėlavimą. Naršyklė siunčia tik įvykio rūšį ir versiją, kiekvieną rūšį daugiausia kartą per puslapio įkėlimą. Žurnale fiksuojami skaičiaus slenksčiai per minutę. Tai apytiksliai signalai, jų negalima laikyti tiksliu klaidų ar naudotojų skaičiumi.
