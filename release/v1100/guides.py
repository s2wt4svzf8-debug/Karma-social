from pathlib import Path
from html import escape
import re
GUIDES={
'strategy':('Kada taupyti specialias kortas?', 'When to save special cards',
[
('Sprendimas ant devynakės','Ant stalo guli devynakė, o rankoje turi valetą, dvejetą ir dešimtakę. Visos trys kortos tinka. Jei krūvelė nedidelė, pradėk nuo valeto. Taip kitam žaidėjui paliksi aukštą ribą, o rankoje liks du būdai išsigelbėti vėliau. Kai krūvoje daug kortų ir nė vienas varžovas nebenori jų paimti, dešimtakės vertė išauga.',
'Playing on a nine','Imagine a nine on the pile and a jack, a two and a ten in your hand. All three are legal. With a small pile, lead with the jack. That leaves a high target for the next player and two ways out for you later. As the pile grows, clearing it with your ten becomes more valuable.'),
('Dvejetas pakeičia situaciją visiems','Dvejetas tinka ant bet kokios vertės, tačiau žaidėjas po tavęs irgi galės rinktis laisvai. Jei jam liko viena silpna atversta korta, geriau išlaikyti aukštą ribą. Jei kitas esi tu po krūvos pašalinimo, pirmiausia atsikratyk žemos kortos, kurią vėliau padėti būtų sunku.',
'A two changes the next turn','A two fits on any rank, but the next player is free to play low. If their final face-up card is weak, keep the target high when possible. Whenever a cleared pile leaves you on lead, use the opening to get rid of a low card that might otherwise get stuck.'),
('Kada verta mesti trejetą?','Trejetas ypač stiprus, kai kitas žaidėjas beveik baigė partiją. Įprastose taisyklėse jis pasiima krūvą ir praleidžia ėjimą. Jei krūvoje vos viena korta, kartais naudingiau palaukti. Tačiau paskutinės varžovo kortos akivaizdoje net mažas paėmimas gali nulemti rezultatą.',
'Timing a three','A three is especially useful when the next player is about to finish. Under standard rules that player picks up the pile and skips a turn. With just one card in the pile it can pay to wait, unless that opponent is down to their final card.'),
('Dvi vienodos ir partijos pabaiga','Dvi damas gali padėti kartu ant damos. Ant žemesnės kortos galėsi dėti tik vieną iš jų. Dar prieš ištuštindamas ranką patikrink savo atverstas stalo kortas. Jei tarp jų yra žemų, pasistenk stalo etapą pradėti nuo tuščios krūvos. Užverstų kortų vertės iš anksto nežinai, todėl įvertink, kiek tektų pasiimti nepasisekus.',
'Pairs and the endgame','You can play two queens together on a queen, but only one of the pair on a lower card. Look at your face-up cards before emptying your hand. If they include low cards, try to start that stage with an empty pile. A face-down card is unknown, so consider the cost of picking up the pile if it fails.')]),
'modes':('Kurį režimą rinktis?', 'Choosing a mode',
[
('Pirma partija su botais','Pradėk nuo nemokamos klasikinės partijos su vienu priešininku. Stebėk, kada po ėjimo pasipildo ranka ir kaip keičiasi krūva išmetus dvejetą, trejetą ar dešimtakę. Kitą kartą pasirink keturis žaidėjus. Kol vėl ateis tavo eilė, ant stalo gali pasikeisti kelios kortos, todėl iš anksto numatyk daugiau nei vieną ėjimą.',
'Your first game','Try a free classic game against one bot. Watch the draw pile refill your hand and notice what happens after a two, three or ten. Next, try a table of four. Several cards may land before your next turn, so plan a second option.'),
('Express ar Duo?','Jeigu per pertrauką nori trumpos partijos, rinkis „Express“. Kai prie stalo susirenka keturiese, „Duo“ leidžia žaisti poromis. Prieš padėdamas dvejetą pažiūrėk, kieno eilė po tavęs. Laisvas ėjimas gali padėti komandos draugui arba atverti kelią varžovui. Vertink abiejų komandos narių likusias kortas.',
'Express or Duo?','Choose Express for a shorter game. With four players, Duo lets you play in teams of two. Before playing a two, check who goes next. A free choice of rank could help your teammate or give an opponent a way out. Keep track of both teammates’ cards.'),
('Chaos keičia ėjimų tvarką','Kuriant „Chaos“ kambarį pasirenkami papildomi efektai. Kai įjungtas krypties keitimas, aštuonakė apverčia žaidimo kryptį. Ketverto efektas leidžia praleisti kitą žaidėją. Jei įjungtas tik vienas iš jų, kita korta šio poveikio neturės. Prieš dėliodamas planą perskaityk pasirinktas kambario taisykles.',
'Chaos changes turn order','Chaos rooms use a selection of extra effects. With reverse enabled, an eight changes direction. With freeze enabled, a four skips a player. If only one of these rules is selected, the other card will not trigger its effect. Check the room settings before planning a sequence.'),
('Draugų stalas ir reitingas','Privačiam vakarui su draugais sukurk kambarį ir pasidalink jo kodu tik su dalyviais. Sutarkite dėl ėjimo trukmės. Jei kam nors tai pirma partija, skirkite daugiau laiko. „Ranked“ partijose varžovų rankų peržiūra išjungta, todėl svarbiausia stebėti atverstas kortas ir tai, kokias vertes kiti žaidėjai jau panaudojo.',
'Private rooms and Ranked','For a game with friends, create a private room and share its code only with the players. Agree on a turn timer and give beginners extra time. Hand previews are disabled in Ranked, so pay attention to face-up cards and which ranks have already been played.')]),
'collection-guide':('Kaip surinkti skrynių kolekciją?', 'Building a case collection',
[
('Nuo kurios skrynios pradėti?','Skrynių progresui rinkis nemokamas klasikines partijas prieš botus ir užbaik jas iki galo. Pavyzdžiui, per savaitę užbaigęs dešimt partijų ir laimėjęs penkias pasieksi abu savaitinius tikslus. Nebūtina laimėti penkių kartų iš eilės. Jei žaidi keliuose įrenginiuose, prieš pradėdamas pasirink tą pačią paskyrą.',
'Which case comes first?','Finish free classic matches against bots. Ten completed games with five wins in a week reach both weekly goals. Wins do not need to be consecutive. Sign in to the same account before playing across devices.'),
('Savaitės tikslai','„Classic“ skrynia atrakinama už dešimt užbaigtų partijų, „Royal“ – už penkias pergales. Kiekvieną jų per savaitę galima atidaryti vieną kartą. Savaitė skaičiuojama nuo pirmadienio 00.00 UTC. Jei tikslą pasiekei sekmadienį, atidaryk skrynią dar prieš savaitės pasikeitimą.',
'Weekly goals','Classic unlocks after ten finished games and Royal after five wins. You can open each once per week. The week begins on Monday at midnight UTC. If you reach a goal on Sunday, open that case before the weekly reset.'),
('Ilgalaikės pergalės','Kas 25 įskaitomas pergales gauni galimybę atidaryti „Legendary“, kas 50 – „Mythic“. Šis skaitiklis išlieka pasikeitus savaitei. Jei jau turi 48 pergales, dvi naujos pergalės padės pasiekti kitą abiejų skrynių ribą. Vienos rūšies skrynios atidarymas nesunaudoja kitos skrynios progreso.',
'Long-term wins','Every 25 eligible wins unlocks a Legendary case and every 50 unlocks a Mythic. These wins carry over between weeks. At 48 wins, two more reach both milestones. Opening one type does not spend progress toward the other.'),
('Ką reiškia tikimybės?','Atverk galimų prizų sąrašą skrynios lange. Įprastai prizas parenkamas iš dar neturimų tos skrynios daiktų. Jei liko keturi, kiekvieno tikimybė lygi 25 procentams. Gavus vieną, kiekvieno likusio daikto tikimybė bus maždaug 33 procentai. Surinkus visą rinkinį naujų daiktų iš jo nebelieka. Kosmetika keičia išvaizdą ir nesuteikia stipresnių kortų.',
'Reading the odds','Expand the possible rewards in a case. A regular opening draws from items you do not own. With four left, each has a 25 percent chance. After one drops, each remaining item has about a 33 percent chance. A complete set has no new drops. Cosmetic items change the look of your game without improving your cards.')])}

def build(public,save):
    base=(public/'info-rules.html').read_text()
    live=(public/'info-rules-display.html').read_text()
    head=live[live.index('<script async'):live.index('</head>')]
    ad=live[live.index('<aside class="karma-promo"'):live.index('</aside>')+8]
    gate=Path('release/v1100/consent.js').read_text()
    ad=ad.replace('<aside ','<aside hidden ').replace('(adsbygoogle = window.adsbygoogle || []).push({});',gate)
    head+='<style>.karma-promo[hidden]{display:none}.karma-promo{min-height:110px;margin:42px auto}#karmaPrivacy{padding:10px 0;font:inherit;color:#efd29a;background:none;border:none;text-decoration:underline;cursor:pointer}</style>'
    preview=re.search(r'<div id="preview-slot".*?</div>',Path('owner-rules.html').read_text(),re.S)[0]
    nav='<nav aria-label="Gidai / Guides"><a href="/strategy">Taktika / Strategy</a><a href="/modes">Režimai / Modes</a><a href="/collection-guide">Skrynios / Cases</a></nav>'
    sitemap=(public/'sitemap.xml').read_text()
    for name in ['rules','about',*GUIDES]:
        path=public/f'info-{name}.html'
        if name in GUIDES:
            lt,en,sections=GUIDES[name]
            html=base[:base.index('<article')].replace('/rules"',f'/{name}"').replace('Žaidimo taisyklės / How to play',lt+' / '+en)
            html=re.sub('<title>.*?</title>',f'<title>{lt} / {en} · KARMA</title>',html)
            html=re.sub('<meta name="description" content="[^"]*">',f'<meta name="description" content="{escape(sections[0][1][:156])}">',html)
            for lang,i in [('lt',0),('en',2)]:
                html+=f'<article id="{lang}" lang="{lang}">'
                for j,part in enumerate(sections):
                    if j==2 and i==0:html+='<!--slot-->'
                    html+=f'<h2>{escape(part[i])}</h2><p>{escape(part[i+1])}</p>'
                html+='</article>'
            html+=base[base.index('</main>'):]
            sitemap=sitemap.replace('</urlset>',f'<url><loc>https://karma-online.onrender.com/{name}</loc></url></urlset>')
        else:
            html=path.read_text()
            anchor='<h2>3. Specialios kortos</h2>' if name=='rules' else '<div class="grid">'
            html=html.replace(anchor,'<!--slot-->'+anchor,1)
        assert html.count('<!--slot-->')==1
        html=html.replace('</main>',nav+'</main>')
        save(path,html.replace('<!--slot-->',''))
        owner=re.sub(r'<script\b.*?</script>','',html,flags=re.S)
        Path(f'owner-{name}.html').write_text(owner.replace('<!--slot-->',preview))
        full=html.replace('</head>',head+'</head>').replace('<!--slot-->',ad)
        full=full.replace('<main class="wrap">','<main class="wrap"><button hidden id="karmaPrivacy">Privatumo pasirinkimai / Privacy choices</button>')
        assert full.count('data-ad-slot="8798953199"')==1 and full.count('requestOnce(){')==1
        save(public/f'info-{name}-display.html',full)
    save(public/'sitemap.xml',sitemap)
    for name in ['privacy','privacy-settings']:
        path=public/f'info-{name}.html'
        s=path.read_text().replace('Puslapiuose „Apie KARMA“ ir „Išsamios taisyklės“','Žaidimo aprašyme, taisyklėse ir taktikos, režimų bei skrynių giduose').replace('The About and How to play pages','The About, Rules, Strategy, Modes and Cases guides').replace('puslapio apačioje','puslapyje').replace('at the bottom of','on').replace('2026-12-29','2026-12-30').replace('29 December 2026','30 December 2026')
        save(path,s)
