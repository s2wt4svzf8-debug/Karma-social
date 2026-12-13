(() => {
  'use strict';
  const KEY = 'karma_ui_language_v104',
    languages = ['lt', 'en', 'ru'];
  const translations = {
    'Prieš botus': {en:'Against bots',ru:'Против ботов'},
    'Žaisk su tikrais žaidėjais · nemokamai': {en:'Play with real players · free',ru:'Играй с реальными игроками · бесплатно'},
    'XP · be žetonų įnašo': {en:'XP · no token entry fee',ru:'XP · без взноса жетонов'},
    'XP · virtualių žetonų įnašas': {en:'XP · virtual token entry fee',ru:'XP · взнос виртуальных жетонов'},

    '♛ Lygio apdovanojimai': {en:'♛ Level rewards',ru:'♛ Награды за уровень'},
    'Rėmeliai ir skinai už LEVEL': {en:'Frames and skins for LEVEL',ru:'Рамки и дизайны за LEVEL'},
    '‹ Atgal į apdovanojimus': {en:'‹ Back to rewards',ru:'‹ Назад к наградам'},
    'Inventorius': {en:'Inventory',ru:'Инвентарь'},
    'Tavo inventorius – turimi skinai, avatarai ir titulai.': {en:'Your inventory — owned skins, avatars and titles.',ru:'Твой инвентарь — доступные дизайны, аватары и титулы.'},
    'LYGIO APDOVANOJIMAI': {en:'LEVEL REWARDS',ru:'НАГРАДЫ ЗА УРОВЕНЬ'},
    'Žetonų papildymas': {en:'Top up tokens',ru:'Пополнение жетонов'},
    'Kreditų papildymas': {en:'Top up credits',ru:'Пополнение кредитов'},
    'Tavo likutis': {en:'Your balance',ru:'Твой баланс'},
    'Pasirink, kaip nori papildyti balansą.': {en:'Choose how to top up your balance.',ru:'Выбери способ пополнения баланса.'},
    'Įsigyti papildymą': {en:'Buy a pack',ru:'Купить пакет'},
    'Peržiūrėti mokamus paketus': {en:'View paid packs',ru:'Посмотреть платные пакеты'},
    '▶ Gauti nemokamai': {en:'▶ Get free rewards',ru:'▶ Получить бесплатно'},
    'Atlygiai už reklamas': {en:'Rewards for watching ads',ru:'Награды за просмотр рекламы'},
    'Pasirink žaidimo režimą.': {en:'Choose a game mode.',ru:'Выбери режим игры.'},
    'Atidaryti žetonų papildymo pasirinkimus': {en:'Open token top-up options',ru:'Открыть способы пополнения жетонов'},
    'Atidaryti kreditų papildymo pasirinkimus': {en:'Open credit top-up options',ru:'Открыть способы пополнения кредитов'},
    'Rodomos siūlomos paketų kainos. Pirkti dar negalima: mokėjimai neįjungti.': {
      en: 'Proposed pack prices. Purchases are not available yet.',
      ru: 'Предлагаемые цены пакетов. Покупки пока недоступны.',
    },
    'Tai bandomasis vietinis balansas, ne pinigai. Išgryninimas nenumatytas. Galutines kainas rodys programėlių parduotuvė.':
      {
        en: 'This is a local test balance, not money. No cash-out. Final prices will be provided by the app store.',
        ru: 'Это локальный тестовый баланс, не деньги. Вывод средств не предусмотрен. Итоговые цены покажет магазин приложений.',
      },
    'Mokėjimai dar neįjungti. Tai siūloma kaina, ne tikras pasiūlymas.': {
      en: 'Payments are not enabled. This is a proposed price, not a live offer.',
      ru: 'Платежи не включены. Это примерная цена, а не действующее предложение.',
    },
    'Pirkimas bus galimas tik patvirtinus saugią mokėjimų integraciją. Šiuo metu balansas nesikeičia.': {
      en: 'Purchases require a verified payment integration. Your balance will not change.',
      ru: 'Покупки требуют проверенной платёжной интеграции. Баланс не изменится.',
    },
    'Paketo peržiūra': { en: 'Pack preview', ru: 'Предпросмотр пакета' },
    'Mokėjimai dar neįjungti': { en: 'Payments not enabled yet', ru: 'Платежи пока недоступны' },
    'Online partija': { en: 'Online match', ru: 'Онлайн-матч' },
    'Kortų peržiūros neveikia RANKED partijose.': {
      en: 'Card peeks are disabled in RANKED matches.',
      ru: 'Просмотр карт отключён в рейтинговых матчах.',
    },
    'Vieši kambariai': { en: 'Public rooms', ru: 'Публичные комнаты' },
    'Kambario matomumas': { en: 'Room visibility', ru: 'Видимость комнаты' },
    'Privatus · prisijungimas su kodu': { en: 'Private · join by code', ru: 'Приватная · по коду' },
    'Viešas · randamas kambarių sąraše': { en: 'Public · listed room', ru: 'Публичная · в списке' },
    'RANKED žaidėjai': { en: 'RANKED players', ru: 'Игроки RANKED' },
    '↻ Atnaujinti': { en: '↻ Refresh', ru: '↻ Обновить' },
    Prisijungti: { en: 'Join', ru: 'Присоединиться' },
    'Daugiau žaidėjų gali reikšti ilgesnį laukimą.': {
      en: 'More players may mean a longer wait.',
      ru: 'Больше игроков — дольше поиск.',
    },
    'Serveris ieško panašaus RP žaidėjų, kvalifikacijoje pirmenybę teikia kitiems naujokams. Partija prasidės susirinkus visiems tikriems žaidėjams.':
      {
        en: 'The server finds similar-RP players, preferring other placement players during qualification. The match starts only when all real players join.',
        ru: 'Сервер ищет игроков с похожим RP. Во время калибровки предпочитает новичков. Матч начнётся, когда соберутся все игроки.',
      },
    'Rask atvirą kambarį ir prisijunk iškart, neįvesdamas kodo.': {
      en: 'Find an open room and join instantly without entering a code.',
      ru: 'Найди открытую комнату и присоединяйся без кода.',
    },
    'Viešas kambarys bus matomas visiems, kol neprasidės partija. Prisijungti galima be kodo.': {
      en: 'A public room stays visible until the match starts. No code needed to join.',
      ru: 'Публичная комната видна до начала матча. Код не требуется.',
    },
    'Kurk privatų kambarį su kodu arba viešą, į kurį kiti prisijungia iš sąrašo. Šios partijos be RP.': {
      en: 'Create a private room with a code, or a public one players can join from a list. No RP in these matches.',
      ru: 'Создай приватную комнату с кодом или публичную для входа из списка. Эти игры без RP.',
    },
    'Pasirink 2, 3 arba 4 žaidėjus. Serveris ieško panašaus RP varžovų; tik RANKED partijos keičia RP.': {
      en: 'Choose 2, 3 or 4 players. Server matches players with similar RP. Only RANKED games change RP.',
      ru: 'Выбери 2, 3 или 4 игрока. Сервер подбирает по RP. Только RANKED изменяет RP.',
    },
    'Šiuo metu atvirų viešų kambarių nėra. Sukurk pirmąjį!': {
      en: 'No open public rooms. Create the first one!',
      ru: 'Нет открытых комнат. Создай первую!',
    },
    Taisyklės: { en: 'Rules', ru: 'Правила' },
    'Žaidimo taisyklės': { en: 'Game rules', ru: 'Правила игры' },
    Žaidėjas: { en: 'Player', ru: 'Игрок' },
    'KARMA ŽAIDĖJAS': { en: 'KARMA PLAYER', ru: 'ИГРОК KARMA' },
    'Žaidėjo profilis': { en: 'Player profile', ru: 'Профиль игрока' },
    'Atidaryti žaidėjo profilį': { en: 'Open player profile', ru: 'Открыть профиль игрока' },
    '1 LYGIS': { en: 'LEVEL 1', ru: 'УРОВЕНЬ 1' },
    LYGIS: { en: 'LEVEL', ru: 'УРОВЕНЬ' },
    lygio: { en: 'level', ru: 'уровня' },
    lygis: { en: 'level', ru: 'уровень' },
    Iki: { en: 'Until', ru: 'До' },
    BANKAS: { en: 'BALANCE', ru: 'БАЛАНС' },
    Kreditai: { en: 'Credits', ru: 'Кредиты' },
    'Žetonų ir kreditų likučiai': { en: 'Token and credit balances', ru: 'Баланс жетонов и кредитов' },
    'Atidaryti banko papildymą parduotuvėje': { en: 'Add tokens in shop', ru: 'Пополнить жетоны в магазине' },
    'Atidaryti kreditų papildymą parduotuvėje': {
      en: 'Add credits in shop',
      ru: 'Пополнить кредиты в магазине',
    },
    'Kasdienės užduotys ir draugai': { en: 'Daily missions and friends', ru: 'Ежедневные задания и друзья' },
    'Dienos užduotys': { en: 'Daily missions', ru: 'Ежедневные задания' },
    Draugai: { en: 'Friends', ru: 'Друзья' },
    'Greitas žaidimas': { en: 'Quick play', ru: 'Быстрая игра' },
    'Žaisk nemokamai arba dėl žetonų': {
      en: 'Play for free or for tokens',
      ru: 'Играй бесплатно или на жетоны',
    },
    'Žaidimas online': { en: 'Online play', ru: 'Онлайн-игра' },
    'Sukurk kambarį · Pakviesk draugus': {
      en: 'Create a room · Invite friends',
      ru: 'Создай комнату · Пригласи друзей',
    },
    'Sukurk kambarį · pakviesk draugus · žaisk gyvai': {
      en: 'Create a room · Invite friends · Play live',
      ru: 'Создай комнату · пригласи друзей · играй онлайн',
    },
    Parduotuvė: { en: 'Shop', ru: 'Магазин' },
    'Kortų ir stalo dizainai': { en: 'Card and table skins', ru: 'Дизайны карт и стола' },
    'Žaidimo nustatymai': { en: 'Game settings', ru: 'Настройки игры' },
    'Žaidėjų skaičius ir taisyklės': { en: 'Players and game rules', ru: 'Игроки и правила' },
    'Žaidimo meniu': { en: 'Game menu', ru: 'Меню игры' },
    'Žaidėjų skaičius': { en: 'Number of players', ru: 'Количество игроков' },
    '2 žaidėjai': { en: '2 players', ru: '2 игрока' },
    '3 žaidėjai': { en: '3 players', ru: '3 игрока' },
    '4 žaidėjai': { en: '4 players', ru: '4 игрока' },
    'TAVO ĖJIMAS': { en: 'YOUR TURN', ru: 'ТВОЙ ХОД' },
    ŽAIDŽIA: { en: 'PLAYING', ru: 'ХОД ИГРОКА' },
    'TAVO KORTOS ANT STALO': { en: 'YOUR TABLE CARDS', ru: 'ТВОИ КАРТЫ НА СТОЛЕ' },
    'TAVO RANKA': { en: 'YOUR HAND', ru: 'ТВОИ КАРТЫ' },
    Vieno: { en: 'One', ru: 'Одного' },
    Visų: { en: 'All', ru: 'Всех' },
    'KORTOS JUDA…': { en: 'CARDS MOVING…', ru: 'КАРТЫ ЛЕТЯТ…' },
    'Tavo ėjimas': { en: 'Your turn', ru: 'Твой ход' },
    'Varžovas renkasi ėjimą…': { en: 'Opponent is thinking…', ru: 'Соперник делает ход…' },
    'Mesti kortą': { en: 'Play card', ru: 'Сыграть карту' },
    'Mesti pasirinktą kortą': { en: 'Play selected card', ru: 'Сыграть выбранную карту' },
    'Mesti pasirinktas': { en: 'Play selected', ru: 'Сыграть выбранные' },
    'Pasiimti krūvą': { en: 'Pick up pile', ru: 'Забрать стопку' },
    'Pasirink kortą': { en: 'Select a card', ru: 'Выбери карту' },
    'Pasirink kortas': { en: 'Select cards', ru: 'Выбери карты' },
    'Rinkis kortą arba pasiimk krūvą savo noru.': {
      en: 'Play a card or pick up the pile.',
      ru: 'Сыграй карту или забери стопку.',
    },
    'Visos kortos telpa ekrane · didesnės per „Visos kortos“': {
      en: 'All cards fit · tap “All cards” to enlarge',
      ru: 'Все карты на экране · нажми «Все карты» для увеличения',
    },
    '▦ Visos kortos': { en: '▦ All cards', ru: '▦ Все карты' },
    'Visos tavo kortos': { en: 'All your cards', ru: 'Все твои карты' },
    'Visos kortos': { en: 'All cards', ru: 'Все карты' },
    'Didesnės kortos – „Visos kortos“': {
      en: 'Larger cards – “All cards”',
      ru: 'Крупные карты – «Все карты»',
    },
    'Brauk į šoną • visas kortas matysi paspaudęs „Visos kortos“': {
      en: 'Swipe sideways · tap “All cards” to view all',
      ru: 'Листай вбок · нажми «Все карты»',
    },
    'Ranka tuščia – rinkis kortą ant stalo': {
      en: 'Empty hand – choose a table card',
      ru: 'Рука пуста – выбери карту на столе',
    },
    'Ranka tuščia – žaisk nuo stalo.': {
      en: 'Empty hand – play from the table.',
      ru: 'Рука пуста – играй со стола.',
    },
    Ėjimas: { en: 'Turn', ru: 'Ход' },
    kortų: { en: 'cards', ru: 'карт' },
    korta: { en: 'card', ru: 'карта' },
    rankoje: { en: 'in hand', ru: 'на руках' },
    Krūva: { en: 'Pile', ru: 'Стопка' },
    'Krūva tuščia': { en: 'Pile is empty', ru: 'Стопка пуста' },
    Kaladė: { en: 'Deck', ru: 'Колода' },
    Tu: { en: 'You', ru: 'Ты' },
    Meniu: { en: 'Menu', ru: 'Меню' },
    '‹ Meniu': { en: '‹ Menu', ru: '‹ Меню' },
    '↻ Iš naujo': { en: '↻ Restart', ru: '↻ Заново' },
    Išeiti: { en: 'Leave', ru: 'Выйти' },
    Atgal: { en: 'Back', ru: 'Назад' },
    Supratau: { en: 'Got it', ru: 'Понятно' },
    'Pradėti partiją': { en: 'Start match', ru: 'Начать матч' },
    'Tęsti partiją': { en: 'Continue match', ru: 'Продолжить матч' },
    'Žaisti dar kartą': { en: 'Play again', ru: 'Играть ещё' },
    Išsaugoti: { en: 'Save', ru: 'Сохранить' },
    Papildyti: { en: 'Add', ru: 'Пополнить' },
    Uždaryti: { en: 'Close', ru: 'Закрыть' },
    'Žaidimas baigtas': { en: 'Game over', ru: 'Игра окончена' },
    'Žaidimas prasidėjo. Tavo ėjimas!': { en: 'Game started. Your turn!', ru: 'Игра началась. Твой ход!' },
    'Pasirink, kaip nori žaisti prieš kompiuterinius varžovus.': {
      en: 'Choose how to play against computer opponents.',
      ru: 'Выбери режим игры против ботов.',
    },
    "2 prieš 2 · Tu ir botas": { en: "2 vs 2 · You and a bot", ru: "2 на 2 · Вы и бот" },
    "6 kortos · Trumpos partijos": { en: "6 cards · Short matches", ru: "6 карт · Быстрые партии" },
    "2 prieš 2": { en: "2 vs 2", ru: "2 на 2" },
    "6 kortos · Be papildymo kaladės": { en: "6 cards · No draw deck", ru: "6 карт · Без колоды добора" },
    "Tu ir Ieva prieš Manto ir Tomo komandą. Laimi komanda, kurios abu nariai pirmieji atsikrato kortų.": { en: "You and Ieva play against Mantas and Tomas. The first team with both players out wins.", ru: "Вы и Иева против Мантаса и Томаса. Побеждает команда, оба игрока которой первыми избавятся от карт." },
    "Pradėk nuo 3 atverstų ir 3 užverstų kortų. Pagrindinės KARMA taisyklės išlieka.": { en: "Start with 3 face-up and 3 face-down cards. Core KARMA rules stay the same.", ru: "Начните с 3 открытых и 3 закрытых карт. Основные правила KARMA сохраняются." },
    "● Tavo komanda": { en: "● Your team", ru: "● Ваша команда" },
    "● Priešininkai": { en: "● Opponents", ru: "● Соперники" },
    "Tu + Ieva (botas)": { en: "You + Ieva (bot)", ru: "Вы + Иева (бот)" },
    "Mantas + Tomas (botai)": { en: "Mantas + Tomas (bots)", ru: "Мантас + Томас (боты)" },
    "Bandomoji partija · XP ir žetonai neskiriami. Kortų peržiūros kreditais išjungtos.": { en: "Practice match · No XP or tokens. Credit reveals are disabled.", ru: "Тестовая партия · Опыт и жетоны не начисляются. Просмотр карт за кредиты отключён." },
    "Komandos draugas": { en: "Teammate", ru: "Союзник" },
    "Priešininkas": { en: "Opponent", ru: "Соперник" },
    "KOMANDOS PERGALĖ!": { en: "TEAM VICTORY!", ru: "ПОБЕДА КОМАНДЫ!" },
    "KOMANDOS PRALAIMĖJIMAS": { en: "TEAM DEFEAT", ru: "ПОРАЖЕНИЕ КОМАНДЫ" },
    "Tavo komanda laimėjo!": { en: "Your team won!", ru: "Ваша команда победила!" },
    "Laimėjo priešininkų komanda!": { en: "The opposing team won!", ru: "Команда соперников победила!" },
    "Tu baigei! Palaikyk komandos draugą.": { en: "You are out! Cheer on your teammate.", ru: "Вы закончили! Поддержите союзника." },
    "Komandos draugas renkasi ėjimą…": { en: "Your teammate is choosing a move…", ru: "Союзник выбирает ход…" },
    "DUO · 2 VS 2": { en: "DUO · 2 VS 2", ru: "DUO · 2 НА 2" },
    "EXPRESS · PRIEŠ BOTUS": { en: "EXPRESS · VS BOTS", ru: "EXPRESS · ПРОТИВ БОТОВ" },
    "● MĖLYNA KOMANDA": { en: "● BLUE TEAM", ru: "● СИНЯЯ КОМАНДА" },
    'Žaisti nemokamai': { en: 'Play for free', ru: 'Играть бесплатно' },
    'Žaisti dėl žetonų': { en: 'Play for tokens', ru: 'Играть на жетоны' },
    'Prieš kompiuterį': { en: 'Vs computer', ru: 'Против компьютера' },
    'PRIEŠ KOMPIUTERĮ': { en: 'VS COMPUTER', ru: 'ПРОТИВ БОТОВ' },
    '♠ NEMOKAMA': { en: '♠ FREE', ru: '♠ БЕСПЛАТНО' },
    'DĖL ŽETONŲ': { en: 'FOR TOKENS', ru: 'НА ЖЕТОНЫ' },
    ĮNAŠAS: { en: 'ENTRY', ru: 'СТАВКА' },
    VIRTUALŪS: { en: 'VIRTUAL', ru: 'ВИРТУАЛЬНЫЕ' },
    Pralaimėjimas: { en: 'Defeat', ru: 'Поражение' },
    'PERGALĖ!': { en: 'VICTORY!', ru: 'ПОБЕДА!' },
    VIETA: { en: 'PLACE', ru: 'МЕСТО' },
    vietoje: { en: 'place', ru: 'месте' },
    vieta: { en: 'place', ru: 'место' },
    'Partijos rezultatai': { en: 'Match results', ru: 'Результаты матча' },
    'Partijos rezultatas': { en: 'Match result', ru: 'Результат матча' },
    'Žetonų pokytis': { en: 'Token change', ru: 'Изменение жетонов' },
    'Gauta partijos': { en: 'Match XP', ru: 'Опыт за матч' },
    'Naujas lygis!': { en: 'Level up!', ru: 'Новый уровень!' },
    'Pasiekimas atrakintas!': { en: 'Achievement unlocked!', ru: 'Достижение открыто!' },
    'Naujas apdovanojimas!': { en: 'New reward!', ru: 'Новая награда!' },
    'Atsikratei visų kortų – pergalė!': {
      en: 'You played all your cards – victory!',
      ru: 'Ты избавился от всех карт – победа!',
    },
    'Likęs paskutinis – pralaimėjimas.': {
      en: 'You finished last – defeat.',
      ru: 'Ты остался последним – поражение.',
    },
    'Partija baigta': { en: 'Match finished', ru: 'Матч завершён' },
    Baigta: { en: 'Finished', ru: 'Завершено' },
    'Paprasta partija': { en: 'Casual match', ru: 'Обычный матч' },
    Nemokama: { en: 'Free', ru: 'Бесплатно' },
    Partijos: { en: 'Matches', ru: 'Матчи' },
    Pergalės: { en: 'Wins', ru: 'Победы' },
    'Pergalių %': { en: 'Win rate', ru: 'Процент побед' },
    'Geriausia serija': { en: 'Best streak', ru: 'Лучшая серия' },
    'Užvertė krūvų': { en: 'Piles cleared', ru: 'Сброшено стопок' },
    'Iš viso XP': { en: 'Total XP', ru: 'Всего XP' },
    'Aukščiausias bankas*': { en: 'Highest balance*', ru: 'Макс. баланс*' },
    'ŽAIDIMO STATISTIKA': { en: 'GAME STATISTICS', ru: 'СТАТИСТИКА ИГРЫ' },
    'UŽIMTOS VIETOS': { en: 'FINISHING POSITIONS', ru: 'ЗАНЯТЫЕ МЕСТА' },
    'KARMA Legenda': { en: 'KARMA Legend', ru: 'Легенда KARMA' },
    'KARMA Meistras': { en: 'KARMA Master', ru: 'Мастер KARMA' },
    Veteranas: { en: 'Veteran', ru: 'Ветеран' },
    'Patyręs žaidėjas': { en: 'Experienced player', ru: 'Опытный игрок' },
    Naujokas: { en: 'Rookie', ru: 'Новичок' },
    NAUJOKAS: { en: 'ROOKIE', ru: 'НОВИЧОК' },
    PATYRĘS: { en: 'EXPERIENCED', ru: 'ОПЫТНЫЙ' },
    VETERANAS: { en: 'VETERAN', ru: 'ВЕТЕРАН' },
    MEISTRAS: { en: 'MASTER', ru: 'МАСТЕР' },
    LEGENDA: { en: 'LEGEND', ru: 'ЛЕГЕНДА' },
    Profilis: { en: 'Profile', ru: 'Профиль' },
    Istorija: { en: 'History', ru: 'История' },
    Ranked: { en: 'Ranked', ru: 'Рейтинг' },
    Pasiekimai: { en: 'Achievements', ru: 'Достижения' },
    Apdovanojimai: { en: 'Rewards', ru: 'Награды' },
    'PASIRINK AVATARĄ': { en: 'CHOOSE AVATAR', ru: 'ВЫБЕРИ АВАТАР' },
    'Pakeisti avatarą': { en: 'Change avatar', ru: 'Сменить аватар' },
    'Pakeisti slapyvardį': { en: 'Change nickname', ru: 'Сменить ник' },
    'Redaguoti slapyvardį': { en: 'Edit nickname', ru: 'Изменить ник' },
    'Naujas slapyvardis': { en: 'New nickname', ru: 'Новый ник' },
    'Išsaugoti slapyvardį': { en: 'Save nickname', ru: 'Сохранить ник' },
    'Atšaukti redagavimą': { en: 'Cancel editing', ru: 'Отменить изменение' },
    'Slapyvardis išsaugotas': { en: 'Nickname saved', ru: 'Ник сохранён' },
    'Avataras pakeistas': { en: 'Avatar changed', ru: 'Аватар изменён' },
    'Slapyvardis: 2–16 raidžių arba skaičių': {
      en: 'Nickname: 2–16 letters or numbers',
      ru: 'Ник: 2–16 букв или цифр',
    },
    'Slapyvardis įrašytas': { en: 'Nickname added', ru: 'Ник добавлен' },
    'PROFILIO RĖMELIAI': { en: 'PROFILE FRAMES', ru: 'РАМКИ ПРОФИЛЯ' },
    'Klasikinis rėmelis': { en: 'Classic frame', ru: 'Классическая рамка' },
    'Pradinis avataro rėmelis.': { en: 'Default avatar frame.', ru: 'Стандартная рамка аватара.' },
    'Bronzinis rėmelis': { en: 'Bronze frame', ru: 'Бронзовая рамка' },
    'Bronzinis profilio rėmelis.': { en: 'Bronze profile frame.', ru: 'Бронзовая рамка профиля.' },
    'Auksinis rėmelis': { en: 'Gold frame', ru: 'Золотая рамка' },
    'Auksinis profilio akcentas.': { en: 'Gold profile accent.', ru: 'Золотое оформление профиля.' },
    'LEGENDOS rėmelis': { en: 'Legend frame', ru: 'Рамка легенды' },
    'Prestižinis rėmelis ir titulas.': {
      en: 'Prestigious frame and title.',
      ru: 'Престижная рамка и титул.',
    },
    'Mėlynos kortos': { en: 'Blue cards', ru: 'Синие карты' },
    'Pradinės kortų nugarėlės.': { en: 'Default card backs.', ru: 'Стандартные рубашки карт.' },
    'Klasikinis stalas': { en: 'Classic table', ru: 'Классический стол' },
    'Pradinis KARMA stalas.': { en: 'Default KARMA table.', ru: 'Стандартный стол KARMA.' },
    'Rubino kortos': { en: 'Ruby cards', ru: 'Рубиновые карты' },
    'Raudonos kortų nugarėlės.': { en: 'Red card backs.', ru: 'Красные рубашки карт.' },
    'Smaragdo kortos': { en: 'Emerald cards', ru: 'Изумрудные карты' },
    'Žalios kortų nugarėlės.': { en: 'Green card backs.', ru: 'Зелёные рубашки карт.' },
    'Obsidiano kortos': { en: 'Obsidian cards', ru: 'Обсидиановые карты' },
    'Tamsiai violetinės kortos.': { en: 'Dark purple cards.', ru: 'Тёмно-фиолетовые карты.' },
    'Miško stalas': { en: 'Forest table', ru: 'Лесной стол' },
    'Žalsvas stalo paviršius.': { en: 'Green table surface.', ru: 'Зелёная поверхность стола.' },
    'Vidurnakčio stalas': { en: 'Midnight table', ru: 'Полуночный стол' },
    'Mėlynai violetinis stalas.': { en: 'Blue-purple table.', ru: 'Сине-фиолетовый стол.' },
    'Raudonmedžio stalas': { en: 'Mahogany table', ru: 'Стол из красного дерева' },
    'Šiltas rudas stalo paviršius.': {
      en: 'Warm brown table surface.',
      ru: 'Тёплая коричневая поверхность.',
    },
    NAUDOJAMAS: { en: 'EQUIPPED', ru: 'ИСПОЛЬЗУЕТСЯ' },
    Naudojamas: { en: 'Equipped', ru: 'Используется' },
    Pasirinkti: { en: 'Equip', ru: 'Выбрать' },
    Atrakinama: { en: 'Unlocks', ru: 'Откроется' },
    Pirkti: { en: 'Buy', ru: 'Купить' },
    Nupirkta: { en: 'Purchased', ru: 'Куплено' },
    Turima: { en: 'Owned', ru: 'Куплено' },
    Nemokamas: { en: 'Free', ru: 'Бесплатно' },
    Nemokamai: { en: 'Free', ru: 'Бесплатно' },
    'Nepakanka kreditų': { en: 'Not enough credits', ru: 'Недостаточно кредитов' },
    'Skinas įsigytas ir pritaikytas': { en: 'Skin purchased and equipped', ru: 'Дизайн куплен и применён' },
    'Šį skiną jau turi': { en: 'You already own this skin', ru: 'Этот дизайн уже куплен' },
    'Išvaizda pakeista': { en: 'Appearance updated', ru: 'Оформление изменено' },
    'KORTŲ NUGARĖLĖS': { en: 'CARD BACKS', ru: 'РУБАШКИ КАРТ' },
    'STALO SKINAI': { en: 'TABLE SKINS', ru: 'ДИЗАЙНЫ СТОЛА' },
    'VALIUTOS IR KREDITŲ PAPILDYMAS': { en: 'TOKENS & CREDITS', ru: 'ЖЕТОНЫ И КРЕДИТЫ' },
    'VIRTUALŪS ŽETONAI': { en: 'VIRTUAL TOKENS', ru: 'ВИРТУАЛЬНЫЕ ЖЕТОНЫ' },
    'PERŽIŪROS KREDITAI': { en: 'PEEK CREDITS', ru: 'КРЕДИТЫ ПРОСМОТРА' },
    'TAVO ŽETONAI': { en: 'YOUR TOKENS', ru: 'ТВОИ ЖЕТОНЫ' },
    'TAVO KREDITAI': { en: 'YOUR CREDITS', ru: 'ТВОИ КРЕДИТЫ' },
    NEMOKAMAI: { en: 'FREE', ru: 'БЕСПЛАТНО' },
    'Virtualaus balanso papildymas': { en: 'Add virtual balance', ru: 'Пополнить виртуальный баланс' },
    'NEMOKAMAS PAPILDYMAS': { en: 'FREE TOP-UP', ru: 'БЕСПЛАТНОЕ ПОПОЛНЕНИЕ' },
    'Pasiektas maksimalaus balanso limitas': { en: 'Maximum balance reached', ru: 'Достигнут лимит баланса' },
    'Tavo bankas': { en: 'Your balance', ru: 'Твой баланс' },
    'MANO SUMA': { en: 'CUSTOM AMOUNT', ru: 'СВОЯ СУММА' },
    'Prizų fondas': { en: 'Prize pool', ru: 'Призовой фонд' },
    'Pvz. 750': { en: 'e.g. 750', ru: 'Напр. 750' },
    'Min.': { en: 'Min.', ru: 'Мин.' },
    daugiausia: { en: 'maximum', ru: 'максимум' },
    'Pirmoji pergalė': { en: 'First victory', ru: 'Первая победа' },
    'Laimėk pirmą partiją.': { en: 'Win your first match.', ru: 'Выиграй первый матч.' },
    Įsibėgėjimas: { en: 'Getting started', ru: 'Входим во вкус' },
    'Užbaik 5 partijas.': { en: 'Complete 5 matches.', ru: 'Заверши 5 матчей.' },
    Nesustabdomas: { en: 'Unstoppable', ru: 'Неудержимый' },
    'Laimėk 3 partijas iš eilės.': { en: 'Win 3 matches in a row.', ru: 'Выиграй 3 матча подряд.' },
    'Dešimtakės meistras': { en: 'Master of tens', ru: 'Мастер десяток' },
    'Panaudok dešimtakę 10 kartų.': { en: 'Play a ten 10 times.', ru: 'Сыграй десятку 10 раз.' },
    'Krūvų valdovas': { en: 'Pile master', ru: 'Повелитель стопок' },
    'Užversk 10 krūvų.': { en: 'Clear 10 piles.', ru: 'Сбрось 10 стопок.' },
    'Užbaik 25 partijas.': { en: 'Complete 25 matches.', ru: 'Заверши 25 матчей.' },
    Čempionas: { en: 'Champion', ru: 'Чемпион' },
    'Laimėk 25 partijas.': { en: 'Win 25 matches.', ru: 'Выиграй 25 матчей.' },
    'Sužaisk 2 partijas': { en: 'Play 2 matches', ru: 'Сыграй 2 матча' },
    'Užbaik dvi partijas bet kuriuo režimu.': {
      en: 'Finish two matches in any mode.',
      ru: 'Заверши два матча в любом режиме.',
    },
    'Specialių kortų meistras': { en: 'Special card master', ru: 'Мастер особых карт' },
    'Panaudok 3 kortas: 2, 3 arba 10.': {
      en: 'Play 3 cards: 2, 3 or 10.',
      ru: 'Сыграй 3 карты: 2, 3 или 10.',
    },
    'Užversk 2 krūvas': { en: 'Clear 2 piles', ru: 'Сбрось 2 стопки' },
    'Panaudok 10 arba surink 4 vienodas.': {
      en: 'Play a 10 or four of a kind.',
      ru: 'Сыграй 10 или четыре одинаковые.',
    },
    'Pirmoji dienos pergalė': { en: 'First daily victory', ru: 'Первая победа за день' },
    'Laimėk bent vieną partiją.': { en: 'Win at least one match.', ru: 'Выиграй хотя бы один матч.' },
    'Šiandien atsiimta': { en: 'Claimed today', ru: 'Получено сегодня' },
    Atsiimti: { en: 'Claim', ru: 'Получить' },
    Atsiimta: { en: 'Claimed', ru: 'Получено' },
    Vykdoma: { en: 'In progress', ru: 'В процессе' },
    Slapyvardis: { en: 'Nickname', ru: 'Ник' },
    'Išsaugota slapyvardžių': { en: 'Saved nicknames', ru: 'Сохранённые ники' },
    'Išsaugotas kontaktas · neprisijungęs online': {
      en: 'Saved contact · offline',
      ru: 'Сохранённый контакт · не в сети',
    },
    'Draugo slapyvardis': { en: "Friend's nickname", ru: 'Ник друга' },
    '+ Pridėti': { en: '+ Add', ru: '+ Добавить' },
    Pašalinti: { en: 'Remove', ru: 'Удалить' },
    'Pašalinta iš sąrašo': { en: 'Removed from list', ru: 'Удалено из списка' },
    'Įrašyk 2–20 simbolių slapyvardį': {
      en: 'Enter a nickname (2–20 chars)',
      ru: 'Введи ник (2–20 символов)',
    },
    'Draugų sąrašas pilnas': { en: 'Friends list is full', ru: 'Список друзей полон' },
    'Šis slapyvardis jau sąraše': { en: 'Nickname already on the list', ru: 'Этот ник уже в списке' },
    Žaidimas: { en: 'Game', ru: 'Игра' },
    'online.': { en: 'online.', ru: 'онлайн.' },
    ONLINE: { en: 'ONLINE', ru: 'ОНЛАЙН' },
    'Sukurti kambarį': { en: 'Create room', ru: 'Создать комнату' },
    '♛ Sukurti kambarį': { en: '♛ Create room', ru: '♛ Создать комнату' },
    '＋ Sukurti kambarį': { en: '＋ Create room', ru: '＋ Создать комнату' },
    'Prisijungti prie kambario': { en: 'Join room', ru: 'Войти в комнату' },
    '♧ Prisijungti prie kambario': { en: '♧ Join room', ru: '♧ Войти в комнату' },
    'Kambario kodas': { en: 'Room code', ru: 'Код комнаты' },
    'KAMBARIO KODAS': { en: 'ROOM CODE', ru: 'КОД КОМНАТЫ' },
    'Prisijungti pagal kodą': { en: 'Join by code', ru: 'Войти по коду' },
    'Ėjimo laikas': { en: 'Turn time', ru: 'Время хода' },
    '10 sekundžių': { en: '10 seconds', ru: '10 секунд' },
    '15 sekundžių': { en: '15 seconds', ru: '15 секунд' },
    '20 sekundžių': { en: '20 seconds', ru: '20 секунд' },
    '30 sekundžių': { en: '30 seconds', ru: '30 секунд' },
    'Žaidėjų limitas': { en: 'Player limit', ru: 'Лимит игроков' },
    'Papildyti ranką iki 3 kortų, kol yra kaladė': {
      en: 'Draw to 3 cards while deck remains',
      ru: 'Добирай до 3 карт, пока есть колода',
    },
    'Išjungus rankos papildymą, likusios neišdalintos kortos nenaudojamos.': {en: 'When hand refill is disabled, undealt cards are not used.', ru: 'Если добор отключён, неразданные карты не используются.'},
    'Leisti mesti tos pačios vertės kortą': {
      en: 'Allow playing the same rank',
      ru: 'Разрешить карту того же ранга',
    },
    'Leisti mesti vienodos vertės kortą': { en: 'Allow same-rank cards', ru: 'Разрешить равные карты' },
    'Kortų animacijos': { en: 'Card animations', ru: 'Анимация карт' },
    '⚙ Online serveris': { en: '⚙ Online server', ru: '⚙ Онлайн-сервер' },
    'Serverio adresas': { en: 'Server address', ru: 'Адрес сервера' },
    'Būsena:': { en: 'Status:', ru: 'Статус:' },
    Neprisijungta: { en: 'Disconnected', ru: 'Не подключено' },
    'Prisijungti iš naujo': { en: 'Reconnect', ru: 'Подключиться снова' },
    '↻ Sugrįžti į partiją': { en: '↻ Return to match', ru: '↻ Вернуться в матч' },
    Kambarys: { en: 'Room', ru: 'Комната' },
    'Pakviesk draugus ir pradėkite partiją.': {
      en: 'Invite friends and start the match.',
      ru: 'Пригласи друзей и начните матч.',
    },
    'Kopijuoti kodą': { en: 'Copy code', ru: 'Скопировать код' },
    Pasiruošęs: { en: 'Ready', ru: 'Готов' },
    Nepasiruošęs: { en: 'Not ready', ru: 'Не готов' },
    '▶ Pradėti partiją': { en: '▶ Start match', ru: '▶ Начать матч' },
    Prisijungta: { en: 'Connected', ru: 'Подключено' },
    Laukiama: { en: 'Waiting', ru: 'Ожидание' },
    'Laisva vieta': { en: 'Free slot', ru: 'Свободное место' },
    Šeimininkas: { en: 'Host', ru: 'Хозяин' },
    Žaidėjai: { en: 'Players', ru: 'Игроки' },
    'Priešininkų kortos': { en: "Opponents' cards", ru: 'Карты соперников' },
    'Pasirink priešininką': { en: 'Choose opponent', ru: 'Выбери соперника' },
    'Rodomos tik rankos kortos. Užverstos stalo kortos lieka paslėptos.': {
      en: 'Only hand cards are shown. Face-down table cards stay hidden.',
      ru: 'Показаны только карты в руке. Закрытые карты на столе скрыты.',
    },
    'Grįžti į stalą': { en: 'Back to table', ru: 'Вернуться к столу' },
    'Tik tau matoma korta': { en: 'Only you can see this card', ru: 'Эту карту видишь только ты' },
    'Atvertei per silpną kortą. Kitiems žaidėjams ji nerodoma.': {
      en: 'You revealed a card too weak to play. Other players cannot see it.',
      ru: 'Ты открыл слишком слабую карту. Другие её не видят.',
    },
    'Netrukus pasiimsi krūvą į ranką.': {
      en: 'You will pick up the pile shortly.',
      ru: 'Скоро ты заберёшь стопку в руку.',
    },
    'Šios kortos dėti negalima': { en: 'You cannot play this card', ru: 'Эту карту нельзя сыграть' },
    'Šis veiksmas dabar negalimas': { en: 'This action is unavailable', ru: 'Действие недоступно' },
    'Užverstos stalo kortos lieka paslėptos. Jei išeisi neišsirinkęs, kreditas nenuskaičiuojamas.': {
      en: 'Face-down cards stay hidden. No credits are charged if you cancel.',
      ru: 'Закрытые карты останутся скрыты. При отмене кредиты не списываются.',
    },
    'Šiuo metu rankoje kortų nėra': { en: 'No cards in hand', ru: 'Нет карт в руке' },
    'Krūvos peržiūra': { en: 'View pile', ru: 'Просмотр стопки' },
    'Apačia → viršus. Iš viso': { en: 'Bottom → top. Total:', ru: 'Снизу → вверх. Всего:' },
    'Paskutinė korta tinklelyje yra dabartinis krūvos viršus.': {
      en: 'The final card in the grid is currently on top of the pile.',
      ru: 'Последняя карта в сетке сейчас находится наверху стопки.',
    },
    'Kaip žaisti?': { en: 'How to play?', ru: 'Как играть?' },
    'Pasuk telefoną vertikaliai': { en: 'Rotate your phone upright', ru: 'Поверни телефон вертикально' },
    'Taip visos kortos, laikmatis ir žaidimo mygtukai bus tinkamai išdėstyti.': {
      en: 'This keeps the cards, timer and controls aligned.',
      ru: 'Так карты, таймер и кнопки будут расположены правильно.',
    },
    'Kiekvienam žaidėjui:': { en: 'Each player starts with:', ru: 'Каждый игрок получает:' },
    '3 užverstos': { en: '3 face-down cards', ru: '3 закрытые карты' },
    ', virš jų': { en: ', above them', ru: ', поверх них' },
    '3 atverstos': { en: '3 face-up cards', ru: '3 открытые карты' },
    ir: { en: 'and', ru: 'и' },
    '3 rankoje': { en: '3 in hand', ru: '3 на руках' },
    '. Tikslas – nelikti paskutiniam su kortomis.': {
      en: '. The goal is not to be the last player holding cards.',
      ru: '. Цель — не остаться последним с картами.',
    },
    '♠ Meti tokią pačią arba stipresnę kortą.': {
      en: '♠ Play a card of the same or higher rank.',
      ru: '♠ Сыграй карту того же или более высокого ранга.',
    },
    'Vieną kortą': { en: 'One card', ru: 'Одну карту' },
    'gali mesti ant bet kurios tinkamos kortos.': {
      en: 'can be played on any valid card.',
      ru: 'можно сыграть на любую допустимую карту.',
    },
    'Dvi vienodas': { en: 'Two matching cards', ru: 'Две одинаковые карты' },
    'gali mesti tik ant viršuje gulinčios tokios pačios kortos.': {
      en: 'can only be played on a card of the same rank.',
      ru: 'можно сыграть только на карту того же ранга.',
    },
    'Tris vienodas': { en: 'Three matching cards', ru: 'Три одинаковые карты' },
    'gali mesti iš karto, net jei viršuje kitos vertės korta (vis tiek turi teisėtai ją permušti).': {
      en: 'can be played together if the move is otherwise valid.',
      ru: 'можно сыграть вместе, если ход допустим.',
    },
    'Keturias vienodas': { en: 'Four matching cards', ru: 'Четыре одинаковые карты' },
    'gali mesti iš karto – krūva užverčiama ir eina kitas žaidėjas. Krūva užverčiama ir tada, kai keturios vienodos susidaro per kelis ėjimus.':
      {
        en: 'can be played at once to clear the pile. A pile is also cleared when four of a kind are played over several turns.',
        ru: 'можно сыграть разом, чтобы сбросить стопку. Стопка сбрасывается и при четырёх одинаковых картах за несколько ходов.',
      },
    '– metama ant bet ko; po jos vėl galima bet kuri korta.': {
      en: '– can be played on anything; the next card can be any rank.',
      ru: '– играется на любую карту; после неё допустима любая.',
    },
    '– parodai kortą; kitas žaidėjas pasiima esamą krūvą ir praleidžia ėjimą. Jei krūva tuščia, tik praleidžia ėjimą.':
      {
        en: '– the next player picks up the pile and skips a turn. If the pile is empty, they just skip.',
        ru: '– следующий игрок забирает стопку и пропускает ход. Если стопка пуста, просто пропускает ход.',
      },
    '– užverčia visą krūvą.': { en: '– clears the whole pile.', ru: '– сбрасывает всю стопку.' },
    '4 vienodos iš eilės': { en: 'Four of a kind', ru: 'Четыре одинаковые подряд' },
    Gali: { en: 'You may', ru: 'Ты можешь' },
    'savo noru pasiimti krūvą': { en: 'voluntarily pick up the pile', ru: 'добровольно забрать стопку' },
    'net turėdamas tinkamą kortą. Kai nelieka kaladės ir rankos kortų, žaidi po vieną pasirinktą': {
      en: 'even if you have a valid card. Once the deck and your hand are empty, play one selected',
      ru: 'даже если есть допустимая карта. Когда колода и рука пусты, сыграй одну выбранную',
    },
    atverstą: { en: 'face-up card', ru: 'открытую карту' },
    '. Jei netinka – pasirinkta korta ir visa krūva grįžta į ranką. Vėliau aklai atverti': {
      en: '. If it cannot be played, take it and the pile into your hand. After that, reveal',
      ru: '. Если она не подходит, забери её и стопку в руку. Затем открывай',
    },
    užverstas: { en: 'face-down cards', ru: 'закрытые карты' },
    'po vieną,': { en: 'one by one,', ru: 'по одной,' },
    'tik per savo ėjimą': { en: 'only on your turn', ru: 'только в свой ход' },
    '; tada eina kiti žaidėjai, kol vėl ateina tavo eilė. Jei užversta korta netinka,': {
      en: '; then the other players take their turns. If your face-down card cannot be played,',
      ru: '; потом ходят остальные игроки. Если закрытая карта не подходит,',
    },
    'ją trumpam pamatai tik tu': { en: 'only you see it briefly', ru: 'её ненадолго видишь только ты' },
    '; priešininkams kortos vertė nerodoma, o krūva grįžta į tavo ranką.': {
      en: '; opponents cannot see its value, and you take the pile into your hand.',
      ru: '; соперники не видят её значение, а ты забираешь стопку в руку.',
    },
    'Ėjimo laikas – 10 sek.': { en: 'Turn time – 10 sec.', ru: 'Время хода – 10 сек.' },
    'Laikui pasibaigus, automatiškai pasiimama krūva. Jei ji tuščia, iš kaladės į ranką paimama viena papildoma korta. Jei tuščia ir kaladė, ėjimas praleidžiamas. Specialių kortų animacijų metu laikas neskaičiuojamas.':
      {
        en: 'When time runs out, you automatically pick up the pile. If it is empty, you draw one card. If the deck is empty too, you skip your turn. Special card animations pause the timer.',
        ru: 'По истечении времени ты автоматически забираешь стопку. Если она пуста, берёшь карту из колоды. Если колода тоже пуста, ход пропускается. На время анимаций таймер останавливается.',
      },
    'Specialios kortos': { en: 'Special cards', ru: 'Особые карты' },
    'trumpai paryškinamos prieš tęsiant žaidimą. Prieš botus': {
      en: 'are highlighted briefly. Against bots,',
      ru: 'ненадолго подсвечиваются. Против ботов',
    },
    'pergalę gauni iškart, kai atsikratai visų savo kortų': {
      en: 'you win as soon as you discard all your cards',
      ru: 'ты побеждаешь, как только избавишься от всех карт',
    },
    '. Pagal nutylėjimą po ėjimo papildoma ranka iki 3 kortų, kol yra kaladė. Dėl šios taisyklės galėsim nuspręsti atskirai.':
      {
        en: '. By default, you draw up to 3 cards while the deck remains.',
        ru: '. По умолчанию рука пополняется до 3 карт, пока в колоде есть карты.',
      },
    'Papildomos galios:': { en: 'Extra abilities:', ru: 'Дополнительные возможности:' },
    'už 1 kreditą gali 4,5 sek. peržiūrėti vieno pasirinkto priešininko ranką, už 3 kreditus – visų aktyvių priešininkų rankas. Pradžioje yra 10 peržiūros kreditų, jų likutis išlieka tarp partijų. Užverstos kortos neatskleidžiamos. Galias galima naudoti bet kuriuo aktyvios partijos momentu; per peržiūrą trumpam sustoja einamojo ėjimo laikmatis. Tikrų mokėjimų nėra.':
      {
        en: "1 credit reveals one opponent's hand for 4.5 seconds; 3 credits reveal all active opponents' hands. You start with 10 peek credits, which carry over between matches. Face-down cards stay hidden. Abilities can be used during a match; the turn timer pauses briefly. No real payments.",
        ru: 'за 1 кредит можно увидеть карты одного соперника на 4,5 секунды, за 3 — карты всех активных соперников. В начале есть 10 кредитов просмотра, они сохраняются между матчами. Закрытые карты остаются скрыты. Способность доступна во время матча, таймер кратко останавливается. Реальных платежей нет.',
      },
    'Animacijos laikinai sustabdo 10 sekundžių laikmatį. Išjunk, jei nori palyginti su ankstesniu, greitesniu vaizdu.':
      {
        en: 'Animations temporarily pause the 10-second timer. Disable them for a faster game.',
        ru: 'Анимации временно останавливают 10-секундный таймер. Отключи их для более быстрой игры.',
      },
    'Nustatymai taikomi naujam žaidimui. Kol kas žaidžiama prieš kompiuterinius varžovus.': {
      en: 'Settings apply to new matches. This mode is against computer opponents.',
      ru: 'Настройки применяются к новым матчам. Этот режим — против ботов.',
    },
    'Įvykdyk misijas žaisdamas paprastas arba žetonų partijas. Atsiimk XP atlygį – naujos misijos atsiras kitą dieną.':
      {
        en: 'Complete missions in free or token matches. Claim XP rewards; new missions arrive tomorrow.',
        ru: 'Выполняй задания в бесплатных матчах или на жетоны. Забирай XP; завтра появятся новые задания.',
      },
    'Atnaujinama pagal įrenginio vietinę kalendorinę dieną. Progresas ir atsiimti atlygiai saugomi šioje naršyklėje, todėl kituose įrenginiuose automatiškai nesinchronizuojami.':
      {
        en: 'Resets each calendar day on this device. Progress and rewards are stored in this browser and are not synced across devices.',
        ru: 'Обновляется каждый день по местному времени устройства. Прогресс и награды хранятся в этом браузере и не синхронизируются между устройствами.',
      },
    'Susidaryk draugų sąrašą būsimiems internetiniams kambariams. Kol kas slapyvardžiai saugomi tik tavo įrenginyje.':
      {
        en: 'Create a list of friends for future online rooms. For now, nicknames are saved only on this device.',
        ru: 'Собери список друзей для будущих онлайн-комнат. Пока ники хранятся только на этом устройстве.',
      },
    'Tai nėra tikros žaidėjų paskyros ar išsiųsti draugystės prašymai. Slapyvardžiai niekur nesiunčiami. Pridėjimas, pakvietimai ir prisijungimo būsena pradės veikti sukūrus online serverį.':
      {
        en: 'These are not real user accounts or friend requests. Names are stored locally. Invites and online status will be available with a linked account system.',
        ru: 'Это не настоящие аккаунты или запросы в друзья. Имена хранятся локально. Приглашения и статусы появятся с системой аккаунтов.',
      },
    'Čia renkami': { en: 'Here you collect', ru: 'Здесь собираются' },
    'apdovanojimai už pasiektus lygius': {
      en: 'rewards for reaching levels',
      ru: 'награды за достигнутые уровни',
    },
    '. Kortų ir stalo išvaizdą įsigysi atskiroje „Parduotuvė“ skiltyje.': {
      en: '. Card and table skins are available in the Shop.',
      ru: '. Дизайны карт и стола доступны в магазине.',
    },
    'Virtualūs žetonai ir kreditai papildomi nemokamai šiame įrenginyje. Tikrieji mokėjimai neįjungti.': {
      en: 'Tokens and credits can be added for free on this device. Real payments are disabled.',
      ru: 'Жетоны и кредиты пополняются бесплатно на этом устройстве. Реальные платежи отключены.',
    },
    'Mokėjimo duomenų neprašoma; tikrų pinigų pirkimai ir žetonų išgryninimas neįjungti. Balansas saugomas tik šioje naršyklėje.':
      {
        en: 'No payment details required. Real-money purchases and cash-outs are disabled. Balances are stored in this browser only.',
        ru: 'Платёжные данные не требуются. Покупки за деньги и вывод средств отключены. Баланс хранится только в этом браузере.',
      },
    'Paskutinės 20 užbaigtų partijų. Ranked rezultatai čia dar nekaupiami.': {
      en: 'Your last 20 matches. Ranked results are not tracked here yet.',
      ru: 'Последние 20 завершённых матчей. Рейтинговые результаты пока не сохраняются.',
    },
    'Ši konkurencinė sistema bus atskira nuo LEVEL. Tikrų žaidėjų reitinguotose online partijose laimėsi arba prarasi rango taškus (RP).':
      {
        en: 'Ranked progression will be separate from LEVEL. In ranked online matches you will gain or lose rank points (RP).',
        ru: 'Рейтинг будет независимым от LEVEL. В рейтинговых онлайн-матчах ты будешь получать или терять рейтинговые очки (RP).',
      },
    'Kol kas žaidimai su botais kelia tik XP. Dabartinis reitingas ir kvalifikacinės partijos nėra aktyvūs.':
      {
        en: 'Bot matches currently give XP only. Ratings and placement matches are not active.',
        ru: 'Матчи с ботами пока дают только XP. Рейтинг и квалификационные матчи неактивны.',
      },
    'Ateities idėja: 10 įvertinimo partijų, reitingo divizionai ir sezoninės lentelės.': {
      en: 'Future plan: 10 placement matches, rank divisions and seasonal leaderboards.',
      ru: 'В будущем: 10 квалификационных матчей, дивизионы и сезонные таблицы лидеров.',
    },
    '* Didžiausias užfiksuotas balansas nuo šio atnaujinimo.': {
      en: '* Highest recorded balance since this update.',
      ru: '* Максимальный баланс с момента этого обновления.',
    },
    'Redaguok slapyvardį paspaudęs pieštuką prie vardo, o avatarą – palietęs jo paveikslėlį. Rėmeliai yra „Apdovanojimuose“, skinai – „Parduotuvėje“.':
      {
        en: 'Tap the pencil to edit your nickname or tap the avatar to change it. Frames are in Rewards; skins are in Shop.',
        ru: 'Нажми на карандаш, чтобы изменить ник, или на аватар, чтобы сменить его. Рамки находятся в «Наградах», дизайны — в «Магазине».',
      },
    'Sukurk kambarį, pakviesk 1–3 draugus ir žaisk realiu laiku. Šis režimas naudoja atskirą serverį; botų žaidimas lieka nepakeistas.':
      {
        en: 'Create a room, invite 1–3 friends and play live. Online games use a dedicated server; bot games are unchanged.',
        ru: 'Создай комнату, пригласи 1–3 друзей и играй в реальном времени. Онлайн-игра работает через сервер; игра с ботами не меняется.',
      },
    'Bendras serveris būtinas tikroms partijoms. Jei žaidimą paleidai pačiame KARMA online serveryje, šį lauką gali palikti tuščią.':
      {
        en: 'A shared server is needed for online matches. Leave this blank when playing on the KARMA server itself.',
        ru: 'Для онлайн-матчей нужен общий сервер. Оставь поле пустым, если игра запущена на самом сервере KARMA.',
      },
    'Online partijos kol kas vyksta be įnašų ir tikrų mokėjimų.': {
      en: 'Online matches currently have no stakes or real payments.',
      ru: 'Онлайн-матчи пока без ставок и реальных платежей.',
    },
    '0 sąraše': { en: '0 in list', ru: '0 в списке' },
    atlikta: { en: 'completed', ru: 'выполнено' },
    atsiimta: { en: 'claimed', ru: 'получено' },
    sąraše: { en: 'in list', ru: 'в списке' },
    ' kortų': { en: ' cards', ru: ' карт' },
    ' kortas': { en: ' cards', ru: ' карты' },
    ' rankoje': { en: ' in hand', ru: ' на руках' },
    ' korta': { en: ' card', ru: ' карта' },
    ' vieta': { en: ' place', ru: ' место' },
    ' žaidėjų': { en: ' players', ru: ' игроков' },
    ' žaidėjais': { en: ' players', ru: ' игроками' },
    'Pasiekimų kolekcija:': { en: 'Achievements unlocked:', ru: 'Открыто достижений:' },
    ' atrakinta. Visi pasiekimai išsaugomi.': {
      en: ' unlocked. All achievements are saved.',
      ru: ' открыто. Все достижения сохранены.',
    },
    'Kol kas nėra užbaigtų partijų. Sužaisk pirmąją ir ji atsiras čia.': {
      en: 'No completed matches yet. Play your first match to see it here.',
      ru: 'Пока нет завершённых матчей. Сыграй первый, и он появится здесь.',
    },
    'Gali mesti 1, 3 arba 4 vienodas; dvi – tik ant tokios pačios kortos.': {
      en: 'You can play 1, 3 or 4 matching cards; two only on the same rank.',
      ru: 'Можно сыграть 1, 3 или 4 одинаковые карты; две — лишь на такой же ранг.',
    },
    'Speciali korta': { en: 'Special card', ru: 'Особая карта' },
    'SPECIALI KORTA': { en: 'SPECIAL CARD', ru: 'ОСОБАЯ КАРТА' },
    'Ši failo peržiūra neleidžia paleisti žaidimo. Tai nėra pats žaidimas!': {
      en: 'This file preview cannot run the game.',
      ru: 'В предварительном просмотре файла игра не запускается.',
    },
    'Visą KARMA ZIP paketą': { en: 'the whole KARMA ZIP package', ru: 'весь ZIP-архив KARMA' },
    'Veikiančioje svetainėje šis pranešimas išnyksta automatiškai.': {
      en: 'This notice disappears when the game runs on a website.',
      ru: 'Это сообщение исчезнет, когда игра запустится на сайте.',
    },
    žaidėjų: { en: 'players', ru: 'игроков' },
    žaidėjais: { en: 'players', ru: 'игроками' },
    žaidėjas: { en: 'player', ru: 'игрок' },
    Pasirinkta: { en: 'Selected', ru: 'Выбрано' },
    'Užverstos kortos': { en: 'Face-down cards', ru: 'Закрытые карты' },
    Priešininkai: { en: 'Opponents', ru: 'Соперники' },
    'Naujas apdovanojimas': { en: 'New reward', ru: 'Новая награда' },
    'Panaudota kreditų:': { en: 'Credits spent:', ru: 'Потрачено кредитов:' },
    'Kortas matysi 4,5 sekundės.': {
      en: 'Cards will be visible for 4.5 seconds.',
      ru: 'Карты будут видны 4,5 секунды.',
    },
    'Rodomos tik rankos kortos. Po peržiūros aktyvaus žaidėjo laikmatis tęsis.': {
      en: 'Only hand cards are shown. The turn timer resumes afterward.',
      ru: 'Показаны только карты в руке. После просмотра таймер продолжится.',
    },
    'Priešininkai kortų rankoje neturi – kreditai nenuskaičiuoti': {
      en: 'Opponents have no cards in hand – no credits charged',
      ru: 'У соперников нет карт в руке — кредиты не списаны',
    },
    'Už 1 kreditą 4,5 sekundės matysi pasirinkto priešininko rankos kortas.': {
      en: 'Spend 1 credit to see one opponent’s hand for 4.5 seconds.',
      ru: 'За 1 кредит увидишь карты одного соперника на 4,5 секунды.',
    },
    'Pasiimta krūva': { en: 'Pile picked up', ru: 'Стопка забрана' },
    'Nėra tinkamų kortų': { en: 'No valid cards', ru: 'Нет подходящих карт' },
    'Įrašyk tinkamą įnašą': { en: 'Enter a valid stake', ru: 'Введи допустимую ставку' },
    'Nepakanka žetonų įnašui': { en: 'Not enough tokens to enter', ru: 'Недостаточно жетонов для взноса' },
    'Nustatymai išsaugoti': { en: 'Settings saved', ru: 'Настройки сохранены' },
    'KARMA bankas': { en: 'KARMA balance', ru: 'Баланс KARMA' },
    'Palikti partiją?': { en: 'Leave the match?', ru: 'Выйти из матча?' },
    'Demo bankas atstatytas': { en: 'Balance reset', ru: 'Баланс восстановлен' },
    'Žaidimo statistika': { en: 'Game statistics', ru: 'Статистика игры' },
    Atidaryti: { en: 'Open', ru: 'Открыть' },
    'Iš viso': { en: 'Total', ru: 'Всего' },
    'Įnašas nuskaičiuojamas prieš partiją. Išėjus iš neužbaigtos partijos jis negrąžinamas. Tik virtualūs žetonai, be išgryninimo ir tikrų pirkimų.':
      {
        en: 'The entry fee is deducted before the match. It is not refunded if you leave early. Virtual tokens only, no real purchases or cash-out.',
        ru: 'Взнос списывается до матча и не возвращается при досрочном выходе. Только виртуальные жетоны, без покупок и вывода денег.',
      },
    'Žaidi su': { en: 'Playing with', ru: 'Игра с' },
    'Pasirink vieną užverstą kortą.': { en: 'Choose a face-down card.', ru: 'Выбери закрытую карту.' },
    'Žalia korta tinka; oranžinė – pasiimsi visą krūvą.': {
      en: 'Green card is playable; orange means you take the pile.',
      ru: 'Зелёная карта подходит; оранжевая — заберёшь всю стопку.',
    },
    Pasirinktas: { en: 'Selected', ru: 'Выбрано' },
    'Pasirink kortas paspausdamas': { en: 'Tap to select cards', ru: 'Нажми, чтобы выбрать карты' },
    Netrukus: { en: 'Shortly', ru: 'Скоро' },
    žaidėjui: { en: 'player', ru: 'игроку' },
    'Nepakanka žetonų': { en: 'Not enough tokens', ru: 'Недостаточно жетонов' },
    'Kol kas draugų sąrašas tuščias.': { en: 'Your friends list is empty.', ru: 'Список друзей пока пуст.' },
    'Įrašyk pirmą slapyvardį!': { en: 'Add your first nickname!', ru: 'Добавь первый ник!' },
    'Šiuo metu naudojama tik virtuali valiuta. Tikrų mokėjimų ir žetonų išgryninimo nėra.': {
      en: 'Only virtual currency is used. There are no real payments or cash-outs.',
      ru: 'Используется только виртуальная валюта. Реальных платежей и вывода средств нет.',
    },
    'LYGIS ·': { en: 'LEVEL ·', ru: 'УРОВЕНЬ ·' },
    'Iš naujo': { en: 'Restart', ru: 'Заново' },
    kortos: { en: 'cards', ru: 'карты' },
    'Jungiamasi…': { en: 'Connecting…', ru: 'Подключение…' },
    Atsijungta: { en: 'Disconnected', ru: 'Отключено' },
    Nepasiekiamas: { en: 'Unavailable', ru: 'Недоступен' },
    'Ryšio klaida': { en: 'Connection error', ru: 'Ошибка соединения' },
    'ONLINE · VIRTUALŪS': { en: 'ONLINE · VIRTUAL', ru: 'ОНЛАЙН · ВИРТУАЛЬНО' },
    'Uždaryti visų kortų rodinį': { en: 'Close full hand', ru: 'Закрыть просмотр всех карт' },
    'Du besijuokiantys jokeriai nugara į nugarą': {
      en: 'Two laughing jokers back to back',
      ru: 'Два смеющихся джокера спиной друг к другу',
    },
    'Trys specialios kortos: 2 širdžių, 3 pikų ir 10 būgnų': {
      en: 'Three special cards: 2 of hearts, 3 of spades, 10 of diamonds',
      ru: 'Три особые карты: двойка червей, тройка пик и десятка бубен',
    },
    'Peržiūrėti krūvą': { en: 'View pile', ru: 'Посмотреть стопку' },
    'Likęs ėjimo laikas': { en: 'Turn time remaining', ru: 'Оставшееся время хода' },
    'Pamatyti pasirinkto priešininko ranką už 1 kreditą': {
      en: "Reveal one opponent's hand for 1 credit",
      ru: 'Посмотреть карты одного соперника за 1 кредит',
    },
    'Pamatyti visų likusių priešininkų rankas už 3 peržiūros kreditus': {
      en: "Reveal all opponents' hands for 3 credits",
      ru: 'Посмотреть карты всех соперников за 3 кредита',
    },
    'Atskiri kortų peržiūros kreditai': { en: 'Card reveal credits', ru: 'Кредиты для просмотра карт' },
    'Papildomi veiksmai': { en: 'Extra actions', ru: 'Дополнительные действия' },
    'Visos kortos rankoje, galima pasirinkti paspaudus': {
      en: 'All hand cards; tap to select',
      ru: 'Все карты в руке; нажми для выбора',
    },
    'Visos kortos rankoje': { en: 'All cards in hand', ru: 'Все карты в руке' },
    'Karma – The Card Game. Žaisk prieš kompiuterinius varžovus. Žaisk prieš kompiuterį ir internetu su draugais.':
      {
        en: 'Karma – The Card Game. Play against bots or online with friends.',
        ru: 'Karma – The Card Game. Играй против ботов или онлайн с друзьями.',
      },
    PROFILIS: { en: 'PROFILE', ru: 'ПРОФИЛЬ' },
    PARDUOTUVĖ: { en: 'SHOP', ru: 'МАГАЗИН' },
    'Čia renkami apdovanojimai už pasiektus lygius. Kortų ir stalo išvaizdą įsigysi atskiroje „Parduotuvė“ skiltyje.':
      {
        en: 'Earn rewards for reaching new levels here. Purchase card and table skins in the Shop.',
        ru: 'Здесь ты получаешь награды за уровни. Скины карт и стола покупаются в Магазине.',
      },
    Naudoji: { en: 'Equipped', ru: 'Выбрано' },
    Įsigyta: { en: 'Owned', ru: 'Куплено' },
    Pradinis: { en: 'Starter', ru: 'Стартовый' },
    'PROFILIO LYGIS': { en: 'PROFILE LEVEL', ru: 'УРОВЕНЬ ПРОФИЛЯ' },
    '◆ VIRTUALŪS ŽETONAI': { en: '◆ VIRTUAL TOKENS', ru: '◆ ВИРТУАЛЬНЫЕ ЖЕТОНЫ' },
    '◈ PERŽIŪROS KREDITAI': { en: '◈ REVEAL CREDITS', ru: '◈ КРЕДИТЫ ПРОСМОТРА' },
    '◆ TAVO ŽETONAI': { en: '◆ YOUR TOKENS', ru: '◆ ТВОИ ЖЕТОНЫ' },
    '◈ TAVO KREDITAI': { en: '◈ YOUR CREDITS', ru: '◈ ТВОИ КРЕДИТЫ' },
    'atrakinta. Visi pasiekimai išsaugomi.': {
      en: 'unlocked. All achievements are saved.',
      ru: 'открыто. Все достижения сохранены.',
    },
    'RANKED · ruošiama': { en: 'RANKED · coming soon', ru: 'РЕЙТИНГ · скоро' },
    'Panaudok 3 specialias kortas': { en: 'Play 3 special cards', ru: 'Сыграй 3 особые карты' },
    'Laimėk vieną partiją': { en: 'Win one match', ru: 'Выиграй один матч' },
    '✓ Atsiimta': { en: '✓ Claimed', ru: '✓ Получено' },
    'Pasirink vienodą įnašą visiems': {
      en: 'Choose the same entry fee for all',
      ru: 'Выбери одинаковый взнос для всех',
    },
    'žaidėjams (kiti – botai).': { en: 'players (others are bots).', ru: 'игроков (остальные — боты).' },
    'Nemokamas žaidimas': { en: 'Free match', ru: 'Бесплатная игра' },
    'Dėl žetonų': { en: 'For tokens', ru: 'На жетоны' },
    NEMOKAMA: { en: 'FREE', ru: 'БЕСПЛАТНО' },
    'Virtualūs žetonai': { en: 'Virtual tokens', ru: 'Виртуальные жетоны' },
    'Priešininkų kortų kreditai': { en: 'Opponent reveal credits', ru: 'Кредиты просмотра карт соперников' },
    'Banko žetonai skirti partijos įnašui. Kreditai leidžia trumpam matyti priešininko rankos kortas ir įsigyti skinus „Parduotuvėje“. Jie veikia abiejuose režimuose.':
      {
        en: "Bank tokens are for match stakes. Credits briefly reveal opponents' hands or buy skins in the Shop. Both currencies are virtual.",
        ru: 'Жетоны нужны для ставок. За кредиты можно ненадолго посмотреть карты соперников или купить скины в Магазине. Обе валюты виртуальные.',
      },
    'Bankas ir kreditai išsaugomi šiame įrenginyje. Išvalius naršyklės duomenis jie gali dingti.': {
      en: 'Tokens and credits are stored on this device and can be lost if browser data is cleared.',
      ru: 'Жетоны и кредиты хранятся на устройстве и могут исчезнуть при очистке браузера.',
    },
    'Partija dar nebaigta. Jei išeisi ar pradėsi iš naujo,': {
      en: 'The match is still in progress. If you leave or restart,',
      ru: 'Матч ещё не завершён. Если выйдешь или начнёшь заново,',
    },
    'įnašas liks prarastas.': { en: 'your entry fee will be lost.', ru: 'твой взнос будет потерян.' },
    'Prieš pradėdamas naują partiją galėsi pasirinkti kitą įnašą.': {
      en: 'You can choose a different entry fee before starting a new match.',
      ru: 'Перед началом нового матча можно выбрать другой взнос.',
    },
    'Gauta partirties': { en: 'XP earned', ru: 'Получено XP' },
    'Gauta patirties': { en: 'XP earned', ru: 'Получено опыта' },
    LAIMĖTA: { en: 'WON', ru: 'ПОБЕДА' },
    UŽBAIGTA: { en: 'FINISHED', ru: 'ЗАВЕРШЕНО' },
    'Pasirink tinkamą įnašą': { en: 'Select a valid stake', ru: 'Выбери допустимую ставку' },
    'Tu atvertei užverstą kortą': { en: 'You revealed a face-down card', ru: 'Ты открыл закрытую карту' },
    'Tu išmetei': { en: 'You played', ru: 'Ты сыграл' },
    'Tu savo noru pasiėmei': { en: 'You chose to pick up', ru: 'Ты решил забрать' },
    krūvą: { en: 'pile', ru: 'стопку' },
    'užvertė krūvą!': { en: 'cleared the pile!', ru: 'сжёг стопку!' },
    '– 4 vienodos užvertė krūvą!': {
      en: '– four of a kind cleared the pile!',
      ru: '– четыре одинаковые карты сожгли стопку!',
    },
    '– ji netiko, todėl pasiėmė': {
      en: "– it couldn't be played, so picked up",
      ru: '– не подошла и пришлось забрать',
    },
    'į ranką.': { en: 'into hand.', ru: 'в руку.' },
    DEŠIMTAKĖ: { en: 'TEN', ru: 'ДЕСЯТКА' },
    Dešimtakė: { en: 'Ten', ru: 'Десятка' },
    'Laukia pasiruošimo': { en: 'Not ready', ru: 'Не готов' },
    'Jungiamasi prie serverio': { en: 'Connecting to server', ru: 'Подключение к серверу' },
    'Nepavyko atidaryti ryšio': { en: "Couldn't connect", ru: 'Не удалось подключиться' },
    'Nėra ryšio su serveriu': { en: 'No server connection', ru: 'Нет соединения с сервером' },
    'Ryšys nutrūko. Bandyk „Prisijungti iš naujo“.': {
      en: 'Connection lost. Try reconnecting.',
      ru: 'Связь потеряна. Попробуй подключиться снова.',
    },
    'Paspausk „Pasiruošęs“, kad šeimininkas galėtų pradėti.': {
      en: 'Press “Ready” so the host can start.',
      ru: 'Нажми «Готов», чтобы хозяин мог начать.',
    },
    'Partiją gali pradėti tik šeimininkas, kai visi pasiruošę.': {
      en: 'Only the host can start when everyone is ready.',
      ru: 'Только хозяин может начать матч, когда все готовы.',
    },
    '✓ Pasiruošęs · atšaukti': { en: '✓ Ready · cancel', ru: '✓ Готов · отменить' },
    'Liko tik vienas priešininkas': { en: 'Only one opponent remains', ru: 'Остался один соперник' },
    'Jei pasirinktas žaidėjas rankoje kortų neturi, kreditai nebus nuskaičiuoti.': {
      en: 'No credits charged if the selected player has no cards in hand.',
      ru: 'Кредиты не спишутся, если у выбранного игрока нет карт в руке.',
    },
    'Už 1 kreditą matysi jo rankos kortas 4,5 sekundės.': {
      en: 'For 1 credit, reveal their hand for 4.5 seconds.',
      ru: 'За 1 кредит увидишь его карты на 4,5 секунды.',
    },
    'Rodomos tik rankos kortos, ne užverstos stalo kortos.': {
      en: 'Only hand cards are shown, not face-down table cards.',
      ru: 'Показываются только карты в руке, не закрытые карты на столе.',
    },
    PRIEŠININKAS: { en: 'OPPONENT', ru: 'СОПЕРНИК' },
    'Rinkis tik vienodos vertės kortas': {
      en: 'Select cards of one rank',
      ru: 'Выбирай карты одного достоинства',
    },
    'Šių kortų mesti negalima': { en: "You can't play those cards", ru: 'Нельзя сыграть эти карты' },
    'Pasirink bent vieną kortą': { en: 'Select at least one card', ru: 'Выбери хотя бы одну карту' },
    'Išeik iš aktyvaus kambario prieš peržiūrą': {
      en: 'Leave the active room before previewing',
      ru: 'Выйди из активной комнаты перед просмотром',
    },
    'Partija prasidėjo!': { en: 'Match started!', ru: 'Матч начался!' },
    'Kortų ir stalo išvaizdą įsigysi atskiroje „Parduotuvė“ skiltyje.': {
      en: 'Buy card and table skins separately in the Shop.',
      ru: 'Скины карт и стола можно купить отдельно в Магазине.',
    },
    RANKED: { en: 'RANKED', ru: 'РЕЙТИНГ' },
    IKI: { en: 'UNTIL', ru: 'ДО' },
    Atversti: { en: 'Reveal', ru: 'Открыть' },
    'TAVO RANKA ·': { en: 'YOUR HAND ·', ru: 'ТВОИ КАРТЫ ·' },
    'Kortos atskrenda…': { en: 'Cards arriving…', ru: 'Карты летят…' },
    'Panaudok 10 arba surink 4 vienodas kortas.': {
      en: 'Play a 10 or four matching cards.',
      ru: 'Сыграй десятку или четыре одинаковые карты.',
    },
    'Balansas papildytas:': { en: 'Balance topped up:', ru: 'Баланс пополнен:' },
    'Peržiūros kreditai': { en: 'Reveal credits', ru: 'Кредиты просмотра' },
    Įsigyti: { en: 'Buy', ru: 'Купить' },
    Įsigytas: { en: 'Purchased', ru: 'Куплено' },
    Patirtis: { en: 'Experience', ru: 'Опыт' },
    'Krūvų peržiūra': { en: 'Pile preview', ru: 'Просмотр стопки' },
    Dvejetas: { en: 'Two', ru: 'Двойка' },
    Trejetas: { en: 'Three', ru: 'Тройка' },
    'Dvejetas!': { en: 'Two!', ru: 'Двойка!' },
    'Trejetas!': { en: 'Three!', ru: 'Тройка!' },
    'Maks.': { en: 'Max.', ru: 'Макс.' },
    Didžiausia: { en: 'Highest', ru: 'Максимум' },
    Žetonai: { en: 'Tokens', ru: 'Жетоны' },
    Draugas: { en: 'Friend', ru: 'Друг' },
    Ranka: { en: 'Hand', ru: 'Рука' },
    'Netinkama korta': { en: 'Invalid card', ru: 'Неподходящая карта' },
    'Atversta netinkama korta:': { en: 'Unplayable card revealed:', ru: 'Открыта неподходящая карта:' },
    Klaida: { en: 'Error', ru: 'Ошибка' },
    'Įvesk 6 simbolių kambario kodą': {
      en: 'Enter a 6-character room code',
      ru: 'Введи код комнаты из 6 символов',
    },
    'Nežinoma komanda': { en: 'Unknown command', ru: 'Неизвестная команда' },
    'Kambario peržiūra – dar neprisijungta prie serverio.': {
      en: 'Room preview — not connected to server.',
      ru: 'Просмотр комнаты — нет подключения к серверу.',
    },
    'Kambario peržiūra': { en: 'Room preview', ru: 'Просмотр комнаты' },
    'Kodas nukopijuotas': { en: 'Code copied', ru: 'Код скопирован' },
    'Paskutinė korta – dabartinis krūvos viršus.': {
      en: 'The last card is the current top of the pile.',
      ru: 'Последняя карта — верх стопки.',
    },
    'Apačia → viršus': { en: 'Bottom → top', ru: 'Снизу → вверх' },
    'Paskutinė korta': { en: 'Last card', ru: 'Последняя карта' },
    'Žetonų papildymas': { en: 'Token top-up', ru: 'Пополнение жетонов' },
    'Kreditų papildymas': { en: 'Credit top-up', ru: 'Пополнение кредитов' },
    žetonų: { en: 'tokens', ru: 'жетонов' },
    kreditų: { en: 'credits', ru: 'кредитов' },
    balansas: { en: 'balance', ru: 'баланс' },
    'Iki 2 lygio': { en: 'To level 2', ru: 'До уровня 2' },
    '(kiti – botai).': { en: '(the others are bots).', ru: '(остальные — боты).' },
    'kiti – botai': { en: 'the others are bots', ru: 'остальные — боты' },
    'spausk peržiūrai': { en: 'tap to view', ru: 'нажми для просмотра' },
    'kortų krūvoje': { en: 'cards in pile', ru: 'карт в стопке' },
    'Pabaiga → viršus': { en: 'Bottom → top', ru: 'Снизу → вверх' },
    'kortų.': { en: 'cards.', ru: 'карт.' },
    'rasi profilyje': { en: 'find it in your profile', ru: 'найдёшь в профиле' },
    'Partija su': { en: 'Match with', ru: 'Матч с' },
    'dėl žetonų': { en: 'for tokens', ru: 'на жетоны' },
    paprasta: { en: 'casual', ru: 'обычная' },
    'vieta · rezultatai': { en: 'place · results', ru: 'место · результаты' },
    Baigei: { en: 'You finished in', ru: 'Ты занял' },
    'vietoje!': { en: 'place!', ru: 'место!' },
    Atverstų: { en: 'Face-up', ru: 'Открытых' },
    užverstų: { en: 'face-down', ru: 'закрытых' },
    'atverstų ir': { en: 'face-up and', ru: 'открытых и' },
    'užverstų kortų': { en: 'face-down cards', ru: 'закрытых карт' },
    'Jų rankoje': { en: 'In their hand', ru: 'На руках' },
    'Prizų fondas (': { en: 'Prize pool (', ru: 'Призовой фонд (' },
    'Pasirink vienodą įnašą': { en: 'Choose the same entry fee', ru: 'Выбери одинаковый взнос' },
    'Krūva ·': { en: 'Pile ·', ru: 'Стопка ·' },
    'Kaladė ·': { en: 'Deck ·', ru: 'Колода ·' },
    Žaisk: { en: 'Play', ru: 'Играй' },
  };
  Object.assign(translations, {
    'KARMA RANKED': { en: 'KARMA RANKED', ru: 'KARMA RANKED' },
    'SEZONAS 01': { en: 'SEASON 01', ru: 'СЕЗОН 01' },
    'TAVO REITINGAS': { en: 'YOUR RANK', ru: 'ТВОЙ РЕЙТИНГ' },
    KVALIFIKACIJA: { en: 'PLACEMENTS', ru: 'КАЛИБРОВКА' },
    '5 PARTIJOS': { en: '5 MATCHES', ru: '5 МАТЧЕЙ' },
    'Įprastos partijos didina LEVEL / XP. Reitingas keičiasi tik RANKED partijose.': {
      en: 'Casual matches increase LEVEL / XP. Only RANKED matches affect your rank.',
      ru: 'Обычные матчи дают LEVEL / XP. Только RANKED-матчи меняют ранг.',
    },
    'Paprasta partija': { en: 'Casual match', ru: 'Обычный матч' },
    '◆ RANKED': { en: '◆ RANKED', ru: '◆ RANKED' },
    'Pasirink žaidimo režimą': { en: 'Choose match mode', ru: 'Выбери режим матча' },
    'Reitingo duomenys bus įkelti prisijungus prie serverio.': {
      en: 'Rank data loads after connecting to the server.',
      ru: 'Рейтинг загрузится после подключения к серверу.',
    },
    'RANK pokytis': { en: 'Rank change', ru: 'Изменение рейтинга' },
    Reitingas: { en: 'Rank rating', ru: 'Рейтинг' },
    'RANK rezultatas išsaugotas serveryje': {
      en: 'Rank result saved on server',
      ru: 'Результат рейтинга сохранён на сервере',
    },
    'Laukiamas patvirtintas rezultatas iš serverio': {
      en: 'Waiting for confirmed server result',
      ru: 'Ожидание подтверждения результата сервером',
    },
    'PAPRASTA ·': { en: 'CASUAL ·', ru: 'ОБЫЧНАЯ ·' },
    'RANKED ·': { en: 'RANKED ·', ru: 'RANKED ·' },
  });
  let lang = 'lt';
  try {
    const saved = localStorage.getItem(KEY);
    if (languages.includes(saved)) lang = saved;
  } catch (_) {}

  Object.assign(translations, {
    'Du būdai žaisti gyvai – su draugais arba varžytis dėl reitingo.': {
      en: 'Two ways to play online — with friends or for rank.',
      ru: 'Два режима онлайн — с друзьями или за рейтинг.',
    },
    Kambariai: { en: 'Rooms', ru: 'Комнаты' },
    'Sukurk privatų kambarį ir pakviesk draugus ar kitus žaidėjus su kodu. Žaiskite be reitingo.': {
      en: 'Create a private room and invite friends or players with the code. No ranked points.',
      ru: 'Создай комнату и пригласи друзей или других игроков по коду. Без рейтинга.',
    },
    'Automatinė 2 žaidėjų paieška pagal RANKED RP – prieš panašaus reitingo varžovą. RANKED partijos keičia RP, o ne LEVEL.':
      {
        en: 'Automatic 2-player pairing by RANKED RP with a similarly rated opponent. RANKED changes RP, not LEVEL.',
        ru: 'Автоматический подбор пары по RP с игроком схожего рейтинга. RANKED меняет RP, а не LEVEL.',
      },
    'RANKED varžovo paieška': { en: 'RANKED matchmaking', ru: 'Поиск соперника RANKED' },
    'Serveris poruoja 2 žaidėjus pagal jų RANKED taškus. Kvalifikacijoje ieško kitų dar nereitinguotų žaidėjų. Jei tinkamo varžovo nėra, paieška gali užtrukti.':
      {
        en: 'The server pairs two players by RANKED rating. Placements prioritize other unranked players. Finding a match may take time.',
        ru: 'Сервер подбирает двух игроков по RP. Во время калибровки ищет других игроков без ранга. Поиск может занять время.',
      },
    '◆ Ieškoti varžovo': { en: '◆ Find opponent', ru: '◆ Найти соперника' },
    'Atšaukti paiešką': { en: 'Cancel search', ru: 'Отменить поиск' },
    'Paieška nepradėta.': { en: 'Search not started.', ru: 'Поиск не начат.' },
    'Varžovo paieška vyksta…': { en: 'Searching for opponent…', ru: 'Поиск соперника…' },
    'Kambario laukimas…': { en: 'Waiting for match…', ru: 'Ожидание матча…' },
    'Nepavyko rasti varžovo. Pabandyk vėliau.': {
      en: 'No opponent found. Try later.',
      ru: 'Соперник не найден. Попробуй позже.',
    },
    'Čia atrakinami profilio rėmeliai ir išskirtiniai skinai už pasiektą LEVEL. Kitus skinus gali įsigyti „Parduotuvėje“.':
      {
        en: 'Unlock profile frames and exclusive skins by gaining LEVEL. Other skins are available in the Shop.',
        ru: 'Открывай рамки и уникальные скины за LEVEL. Другие скины доступны в Магазине.',
      },
    'IŠSKIRTINIAI KORTŲ IR STALO SKINAI': {
      en: 'EXCLUSIVE CARD AND TABLE SKINS',
      ru: 'ЭКСКЛЮЗИВНЫЕ СКИНЫ КАРТ И СТОЛА',
    },
    'Varinis rėmelis': { en: 'Copper frame', ru: 'Медная рамка' },
    'Sidabrinis rėmelis': { en: 'Silver frame', ru: 'Серебряная рамка' },
    'Vandenyno rėmelis': { en: 'Ocean frame', ru: 'Океанская рамка' },
    'Smaragdinis rėmelis': { en: 'Emerald frame', ru: 'Изумрудная рамка' },
    'Rubininis rėmelis': { en: 'Ruby frame', ru: 'Рубиновая рамка' },
    'Ametisto rėmelis': { en: 'Amethyst frame', ru: 'Аметистовая рамка' },
    'Ledinis rėmelis': { en: 'Ice frame', ru: 'Ледяная рамка' },
    'Liepsnos rėmelis': { en: 'Flame frame', ru: 'Огненная рамка' },
    'Žvaigždžių rėmelis': { en: 'Starlight frame', ru: 'Звёздная рамка' },
    'Amžinybės rėmelis': { en: 'Eternal frame', ru: 'Вечная рамка' },
    'KARMA didmeistris': { en: 'KARMA Grandmaster', ru: 'Гроссмейстер KARMA' },
    'Karališkos kortos': { en: 'Royal cards', ru: 'Королевские карты' },
    'Aušros stalas': { en: 'Dawn table', ru: 'Стол рассвета' },
    'Pašvaistės kortos': { en: 'Aurora cards', ru: 'Карты сияния' },
    'Saulės stalas': { en: 'Solar table', ru: 'Солнечный стол' },
    'Šerkšno kortos': { en: 'Frost cards', ru: 'Морозные карты' },
    'Saulėlydžio kortos': { en: 'Sunset cards', ru: 'Карты заката' },
    'Onikso kortos': { en: 'Onyx cards', ru: 'Ониксовые карты' },
    'Levandų kortos': { en: 'Lavender cards', ru: 'Лавандовые карты' },
    'Žarijų kortos': { en: 'Ember cards', ru: 'Угольные карты' },
    'Perlo kortos': { en: 'Pearl cards', ru: 'Жемчужные карты' },
    'Gelmių kortos': { en: 'Deep-sea cards', ru: 'Глубоководные карты' },
    'Smėlio kortos': { en: 'Sand cards', ru: 'Песочные карты' },
    'Ledo stalas': { en: 'Ice table', ru: 'Ледяной стол' },
    'Ugnikalnio stalas': { en: 'Volcano table', ru: 'Вулканический стол' },
    'Karališkas stalas': { en: 'Royal table', ru: 'Королевский стол' },
    'Marmuro stalas': { en: 'Marble table', ru: 'Мраморный стол' },
    'Lagūnos stalas': { en: 'Lagoon table', ru: 'Стол лагуны' },
    'Grafito stalas': { en: 'Graphite table', ru: 'Графитовый стол' },
    'Vario stalas': { en: 'Copper table', ru: 'Медный стол' },
    'Penk i iššūkiai': { en: 'Ten challenges', ru: 'Десять испытаний' },
    Ištvermingas: { en: 'Endurance', ru: 'Выносливый' },
    Šimtininkas: { en: 'Centurion', ru: 'Сотник' },
    'Dviguba sėkmė': { en: 'Double luck', ru: 'Двойная удача' },
    'Pergalių kolekcionierius': { en: 'Win collector', ru: 'Коллекционер побед' },
    'Arenos meistras': { en: 'Arena master', ru: 'Мастер арены' },
    'Penkios iš eilės': { en: 'Five in a row', ru: 'Пять подряд' },
    Nenugalimas: { en: 'Unbeatable', ru: 'Непобедимый' },
    'Dvejetų taktikas': { en: 'Two tactician', ru: 'Тактик двоек' },
    'Trejetų gudruolis': { en: 'Three expert', ru: 'Эксперт троек' },
    'Dešimtakės legenda': { en: 'Ten legend', ru: 'Легенда десяток' },
    'Kruvų naikintojas': { en: 'Pile breaker', ru: 'Мастер стопок' },
    'Visos vietos': { en: 'All places', ru: 'Все места' },
    'Sidabrinis finišas': { en: 'Silver finish', ru: 'Серебряный финиш' },
    'KARMA veteranas': { en: 'KARMA veteran', ru: 'Ветеран KARMA' },
  });

  Object.assign(translations, {
    'Šiltas vario atspalvis.': { en: 'Warm copper tone.', ru: 'Тёплый медный оттенок.' },
    'Šaltas sidabrinis švytėjimas.': { en: 'Cool silver glow.', ru: 'Холодное серебряное свечение.' },
    'Jūros mėlynumo akcentas.': { en: 'Ocean blue accent.', ru: 'Акцент океанической синевы.' },
    'Žalsvas profilio kraštas.': { en: 'Green profile outline.', ru: 'Зелёная рамка профиля.' },
    'Sodrus raudonas atspalvis.': { en: 'Rich ruby-red tone.', ru: 'Насыщенный рубиновый тон.' },
    'Violetinė prabanga.': { en: 'Elegant violet trim.', ru: 'Элегантная фиолетовая отделка.' },
    'Žydras šerkšnas.': { en: 'Icy blue frost.', ru: 'Голубой иней.' },
    'Ugninis akcentas.': { en: 'Fiery accent.', ru: 'Огненный акцент.' },
    'Nakties dangaus spindesys.': { en: 'Starlit-night glow.', ru: 'Сияние ночного неба.' },
    'Ypatingas profilio apvadas.': { en: 'Special profile border.', ru: 'Особая рамка профиля.' },
    'Aukščiausios pakopos profilio rėmelis.': { en: 'Top-tier profile frame.', ru: 'Высшая рамка профиля.' },
    'Kortų nugarėlės už 12 lygį.': {
      en: 'Card backs awarded at level 12.',
      ru: 'Рубашки карт за 12-й уровень.',
    },
    'Stalo skinas už 18 lygį.': { en: 'Table skin awarded at level 18.', ru: 'Скин стола за 18-й уровень.' },
    'Kortų nugarėlės už 38 lygį.': {
      en: 'Card backs awarded at level 38.',
      ru: 'Рубашки карт за 38-й уровень.',
    },
    'Stalo skinas už 55 lygį.': { en: 'Table skin awarded at level 55.', ru: 'Скин стола за 55-й уровень.' },
    'Ledinė žydra nugarėlė.': { en: 'Icy-blue card back.', ru: 'Ледяная голубая рубашка.' },
    'Oranžiniai koralų tonai.': { en: 'Coral-orange tones.', ru: 'Кораллово-оранжевые тона.' },
    'Juoda ir platinos spalva.': { en: 'Black and platinum.', ru: 'Чёрный и платиновый.' },
    'Švelnus violetinis raštas.': { en: 'Soft lavender pattern.', ru: 'Нежный лавандовый узор.' },
    'Juodai raudonas derinys.': { en: 'Black and ember red.', ru: 'Чёрный с красным.' },
    'Šviesios perlamutrinės nugarėlės.': {
      en: 'Light pearl card backs.',
      ru: 'Светлые перламутровые рубашки.',
    },
    'Tamsiai žydra geometrija.': { en: 'Deep-sea blue geometry.', ru: 'Геометрия глубинно-синего цвета.' },
    'Šilti auksiniai tonai.': { en: 'Warm golden tones.', ru: 'Тёплые золотые тона.' },
    'Vėsus mėlynas paviršius.': { en: 'Cool blue table surface.', ru: 'Холодная синяя поверхность.' },
    'Tamsus, raudonai švytintis paviršius.': {
      en: 'Dark red-glowing surface.',
      ru: 'Тёмная поверхность с красным свечением.',
    },
    'Gilus purpurinis paviršius.': { en: 'Deep purple table.', ru: 'Тёмно-пурпурный стол.' },
    'Akmeninis pilkas paviršius.': { en: 'Stone-gray table.', ru: 'Каменно-серый стол.' },
    'Skaisčiai žalias žydras paviršius.': {
      en: 'Bright turquoise table.',
      ru: 'Яркая бирюзовая поверхность.',
    },
    'Minimalistinis tamsus paviršius.': { en: 'Minimalist dark table.', ru: 'Минималистичный тёмный стол.' },
    'Metalinio atspalvio stalas.': { en: 'Metallic copper table.', ru: 'Стол медного оттенка.' },
    'Užbaik 10 partijų.': { en: 'Finish 10 matches.', ru: 'Заверши 10 матчей.' },
    'Užbaik 50 partijų.': { en: 'Finish 50 matches.', ru: 'Заверши 50 матчей.' },
    'Užbaik 100 partijų.': { en: 'Finish 100 matches.', ru: 'Заверши 100 матчей.' },
    'Laimėk 5 partijas.': { en: 'Win 5 matches.', ru: 'Победи в 5 матчах.' },
    'Laimėk 10 partijų.': { en: 'Win 10 matches.', ru: 'Победи в 10 матчах.' },
    'Laimėk 50 partijų.': { en: 'Win 50 matches.', ru: 'Победи в 50 матчах.' },
    'Laimėk 5 partijas iš eilės.': { en: 'Win 5 matches in a row.', ru: 'Победи 5 раз подряд.' },
    'Laimėk 10 partijų iš eilės.': { en: 'Win 10 matches in a row.', ru: 'Победи 10 раз подряд.' },
    'Panaudok dvejetą 20 kartų.': { en: 'Play a two 20 times.', ru: 'Используй двойку 20 раз.' },
    'Panaudok trejetą 20 kartų.': { en: 'Play a three 20 times.', ru: 'Используй тройку 20 раз.' },
    'Panaudok dešimtakę 50 kartų.': { en: 'Play a ten 50 times.', ru: 'Используй десятку 50 раз.' },
    'Užversk 50 krūvų.': { en: 'Clear 50 piles.', ru: 'Убери 50 стопок.' },
    'Užimk 1, 2, 3 ir 4 vietas.': {
      en: 'Finish in 1st, 2nd, 3rd and 4th.',
      ru: 'Займи 1, 2, 3 и 4-е места.',
    },
    '10 kartų užimk antrą vietą.': { en: 'Finish second 10 times.', ru: 'Займи 2-е место 10 раз.' },
    'Užbaik 250 partijų.': { en: 'Finish 250 matches.', ru: 'Заверши 250 матчей.' },
    'Dešimt iššūkių': { en: 'Ten challenges', ru: 'Десять испытаний' },
    'Penkios pergalės': { en: 'Five wins', ru: 'Пять побед' },
    'Krūvų naikintojas': { en: 'Pile breaker', ru: 'Разрушитель стопок' },
    'Ieškoti kitos RANKED partijos': { en: 'Find another RANKED match', ru: 'Найти следующий матч RANKED' },
  });

  Object.assign(translations, {
    'Kurk privatų kambarį su kodu arba viešą, į kurį kiti prisijungia iš sąrašo. Šios partijos be RP.': {
      en: 'Create a private room with a code or a public room anyone can join from the list. No RP.',
      ru: 'Создай приватную комнату с кодом или публичную, доступную из списка. Без RP.',
    },
    'Pasirink 2, 3 arba 4 žaidėjus. Serveris ieško panašaus RP varžovų; tik RANKED partijos keičia RP.': {
      en: 'Choose 2, 3 or 4 players. Find opponents with similar RP; only RANKED changes rating.',
      ru: 'Выбери 2, 3 или 4 игрока. Поиск соперников по RP; рейтинг меняется только в RANKED.',
    },
    'Privatus kambarys': { en: 'Private room', ru: 'Приватная комната' },
    'Prisijungti prie privataus kambario': { en: 'Join private room', ru: 'Войти в приватную комнату' },
    'Pasirink partijos dydį. Serveris ieško panašaus RP žaidėjų, kvalifikacijoje pirmenybę teikia kitiems naujokams. Partija prasidės susirinkus visiems tikriems žaidėjams.':
      {
        en: 'Choose the match size. The server finds players with similar RP, preferring other placement players. The match starts when everyone joins.',
        ru: 'Выбери число игроков. Сервер ищет соперников с похожим RP, особенно во время калибровки. Игра начнётся, когда все присоединятся.',
      },
    'Kambario matomumas': { en: 'Room visibility', ru: 'Видимость комнаты' },
    'Vieši kambariai': { en: 'Public rooms', ru: 'Публичные комнаты' },
    'RANKED žaidėjai': { en: 'RANKED players', ru: 'Игроки RANKED' },
    'Prisijungti pagal kodą': { en: 'Join by code', ru: 'Войти по коду' },
    'Kambario kodas': { en: 'Room code', ru: 'Код комнаты' },
    'Viešas kambarys bus matomas visiems, kol neprasidės partija. Prisijungti galima be kodo.': {
      en: 'Public rooms appear in the list until a match starts. No code is needed.',
      ru: 'Публичная комната видна в списке до начала матча. Код не нужен.',
    },
  });
  const sourceForText = new WeakMap(),
    sourceForAttr = new WeakMap();
  const escaped = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  Object.assign(translations, {
    'Dovanų kodai': { en: 'Gift codes', ru: 'Подарочные коды' },
    '🎁 Dovanų kodai': { en: '🎁 Gift codes', ru: '🎁 Подарочные коды' },
    'REDEEM · Mano kodas': { en: 'REDEEM · My code', ru: 'REDEEM · Мой код' },
    'REDEEM · Panaudoti kodą': { en: 'REDEEM · Redeem a code', ru: 'REDEEM · Активировать код' },
    'Dovanų arba pakvietimo kodas': { en: 'Gift or referral code', ru: 'Подарочный код или код приглашения' },
    Panaudoti: { en: 'Redeem', ru: 'Активировать' },
    'MANO KODAS': { en: 'MY CODE', ru: 'МОЙ КОД' },
    'Sukurk savo unikalų kodą': { en: 'Create your unique code', ru: 'Создай уникальный код' },
    'Sukurti kodą': { en: 'Create code', ru: 'Создать код' },
    'Kopijuoti kodą': { en: 'Copy code', ru: 'Копировать код' },
    Panaudojo: { en: 'Redeemed', ru: 'Использовали' },
    Įvykdė: { en: 'Qualified', ru: 'Выполнили' },
    Uždirbta: { en: 'Earned', ru: 'Заработано' },
    'Abiem po 2 500 ◆, kai naujokas užbaigia 5 tinkamas viešas arba automatinio Ranked žaidimo partijas su bent 3 skirtingais varžovais. Iki 10 pakviestų žaidėjų.':
      {
        en: '2,500 ◆ each when a newcomer completes 5 eligible public or matchmade Ranked games against at least 3 distinct opponents. Up to 10 referrals.',
        ru: 'По 2 500 ◆ каждому, когда новичок завершит 5 подходящих публичных или рейтинговых матчей с автоподбором против минимум 3 разных соперников. До 10 приглашённых.',
      },
    'Savo kodo naudoti negalima. Vienas naujokas – vienas kvietėjas.': {
      en: 'You cannot use your own code. One newcomer, one referrer.',
      ru: 'Нельзя использовать свой код. Один новичок — один пригласивший.',
    },
    'Savo kodo naudoti negalima.': {
      en: 'You cannot use your own code.',
      ru: 'Нельзя использовать свой код.',
    },
    'WEB TESTAVIMAS · kodai ir pakvietimai saugomi tik šiame įrenginyje. Demo kodas: KARMADEMO.': {
      en: 'WEB TEST · codes and referrals are stored only on this device. Demo code: KARMADEMO.',
      ru: 'WEB ТЕСТ · коды и приглашения сохраняются только на этом устройстве. Демо-код: KARMADEMO.',
    },
    'TEST · imituoti panaudojimą': { en: 'TEST · simulate a redemption', ru: 'ТЕСТ · имитация активации' },
    'TEST · imituoti 5 tinkamas partijas': {
      en: 'TEST · simulate 5 eligible games',
      ru: 'ТЕСТ · имитация 5 подходящих матчей',
    },
    'ADMIN · kurti dovanų kodą': { en: 'ADMIN · create a gift code', ru: 'ADMIN · создать подарочный код' },
    'Galiojimas (dienomis)': { en: 'Validity (days)', ru: 'Срок действия (дни)' },
    'Panaudojimų limitas': { en: 'Redemption limit', ru: 'Лимит активаций' },
    'Kosmetika / avataras / titulas': { en: 'Cosmetics / avatar / title', ru: 'Косметика / аватар / титул' },
    'Be skino': { en: 'No skin', ru: 'Без скина' },
    'Sukurti dovanų kodą': { en: 'Create gift code', ru: 'Создать подарочный код' },
    'Kodas panaudotas.': { en: 'Code redeemed.', ru: 'Код активирован.' },
    'Asmeninis kodas sukurtas.': { en: 'Personal code created.', ru: 'Личный код создан.' },
    'Dovanų kodas sukurtas.': { en: 'Gift code created.', ru: 'Подарочный код создан.' },
    'Interaktyvus apmokymas': { en: 'Interactive tutorial', ru: 'Интерактивное обучение' },
    'Mokomosios užduotys': { en: 'Tutorial exercises', ru: 'Обучающие задания' },
    'MOKOMOJI UŽDUOTIS': { en: 'TUTORIAL EXERCISE', ru: 'ОБУЧАЮЩЕЕ ЗАДАНИЕ' },
    'Ant stalo yra 7♠. Kurią kortą gali mesti?': {
      en: 'There is a 7♠ on the table. Which card can you play?',
      ru: 'На столе 7♠. Какую карту можно сыграть?',
    },
    'Gali mesti tokios pačios arba didesnės vertės kortą.': {
      en: 'Play a card of equal or higher rank.',
      ru: 'Можно сыграть карту такого же или более высокого достоинства.',
    },
    'Ant stalo yra A♠. Kuri speciali korta leidžia iš naujo pradėti vertes?': {
      en: 'There is an A♠ on the table. Which special card resets the rank?',
      ru: 'На столе A♠. Какая особая карта сбрасывает достоинство?',
    },
    '2 metama ant bet kurios kortos. Po jos vėl tinka bet kuri korta.': {
      en: 'A 2 can be played on any card. Any card may follow it.',
      ru: 'Двойку можно сыграть на любую карту. После неё подходит любая карта.',
    },
    'Kuri korta priverčia kitą žaidėją pasiimti krūvą ir praleisti ėjimą?': {
      en: 'Which card makes the next player pick up the pile and skip their turn?',
      ru: 'Какая карта заставляет следующего игрока забрать стопку и пропустить ход?',
    },
    '3 perduoda esamą krūvą kitam žaidėjui ir praleidžia jo ėjimą.': {
      en: 'A 3 passes the pile to the next player and skips their turn.',
      ru: 'Тройка передаёт стопку следующему игроку и пропускает его ход.',
    },
    'Kuri korta užverčia krūvą?': { en: 'Which card clears the pile?', ru: 'Какая карта убирает стопку?' },
    '10 pašalina krūvą. Keturių vienodų kortų seka taip pat ją pašalina.': {
      en: 'A 10 clears the pile. Four consecutive cards of the same rank also clear it.',
      ru: 'Десятка убирает стопку. Четыре одинаковые карты подряд тоже убирают её.',
    },
    'Neturi tinkamos rankos kortos. Ką gali daryti?': {
      en: 'You have no playable card in hand. What can you do?',
      ru: 'В руке нет подходящей карты. Что делать?',
    },
    'Mesti 4': { en: 'Play 4', ru: 'Сыграть 4' },
    'Praleisti savo noru': { en: 'Skip voluntarily', ru: 'Пропустить ход добровольно' },
    'Pasiėmęs krūvą tęsi žaidimą per kitą savo ėjimą.': {
      en: 'After picking up the pile, continue on your next turn.',
      ru: 'Забрав стопку, продолжай в свой следующий ход.',
    },
    'Kaladė ir ranka tuščios. Ką žaidi toliau?': {
      en: 'Your hand and the deck are empty. What do you play next?',
      ru: 'Колода и рука пусты. Что играть дальше?',
    },
    'Užverstas iš karto': { en: 'Face-down cards immediately', ru: 'Сразу закрытые карты' },
    'Atverstas po vieną': { en: 'Face-up cards one at a time', ru: 'Открытые карты по одной' },
    'Pasiimi visas stalo kortas': { en: 'Pick up all table cards', ru: 'Забрать все карты со стола' },
    'Pirmiausia žaidi atverstas, paskui aklai po vieną užverstą kortą. Tikslas – atsikratyti kortų.': {
      en: 'Play face-up cards first, then blind face-down cards one at a time. Get rid of all your cards.',
      ru: 'Сначала играй открытые карты, затем закрытые вслепую по одной. Цель — избавиться от карт.',
    },
    'Bandyk dar kartą.': { en: 'Try again.', ru: 'Попробуй ещё раз.' },
    'Tęsti ›': { en: 'Continue ›', ru: 'Далее ›' },
    'Apmokymas baigtas!': { en: 'Tutorial complete!', ru: 'Обучение завершено!' },
    'Dabar esi pasiruošęs žaisti. Už pirmą užbaigimą – 1 000 ◆.': {
      en: 'You are ready to play. Earn 1,000 ◆ for your first completion.',
      ru: 'Теперь ты готов играть. За первое прохождение — 1 000 ◆.',
    },
    'Užbaigti apmokymą': { en: 'Finish tutorial', ru: 'Завершить обучение' },
    'Apmokymas užbaigtas': { en: 'Tutorial completed', ru: 'Обучение завершено' },
    'Apmokymas užbaigtas. Dovana suteikiama tik kartą.': {
      en: 'Tutorial complete. Reward is granted once.',
      ru: 'Обучение завершено. Награда выдаётся один раз.',
    },
    'Ačiū, kad žaidi KARMA!': { en: 'Thank you for playing KARMA!', ru: 'Спасибо, что играешь в KARMA!' },
    'Grįžti į meniu': { en: 'Return to menu', ru: 'В меню' },
    'Prisijunk, kad galėtum panaudoti arba susikurti kodą.': {
      en: 'Sign in to redeem or create a code.',
      ru: 'Войди, чтобы активировать или создать код.',
    },
    'Prisijunk ir pakartok apmokymą, kad gautum paskyros apdovanojimą.': {
      en: 'Sign in and repeat the tutorial to receive your account reward.',
      ru: 'Войди и повтори обучение, чтобы получить награду.',
    },
    'Kodas jau naudojamas arba jau turi savo kodą.': {
      en: 'Code unavailable or you already have your own code.',
      ru: 'Код занят или у тебя уже есть личный код.',
    },
    'Kodas nerastas.': { en: 'Code not found.', ru: 'Код не найден.' },
    'Kodas jau panaudotas arba balanso riba pasiekta.': {
      en: 'Code already redeemed or balance limit reached.',
      ru: 'Код уже активирован или достигнут лимит баланса.',
    },
    'Nėra laukiančių pakvietimų.': { en: 'No pending referrals.', ru: 'Нет ожидающих приглашений.' },
  });
  Object.assign(translations, {
    'PASIRINK RĖMELĮ': { en: 'CHOOSE A FRAME', ru: 'ВЫБЕРИ РАМКУ' },
    'Rėmelis pakeistas': { en: 'Frame changed', ru: 'Рамка изменена' },
    'Veiksmas nepavyko': { en: 'Action failed', ru: 'Не удалось выполнить действие' },
    'Prisijunk prie paskyros.': { en: 'Sign in to your account.', ru: 'Войди в аккаунт.' },
    'Kodas: 4–20 A–Z, 0–9, _ arba - simbolių.': {
      en: 'Code: 4–20 characters (A–Z, 0–9, _ or -).',
      ru: 'Код: 4–20 символов (A–Z, 0–9, _ или -).',
    },
    'Kodas jau naudojamas.': { en: 'Code is already taken.', ru: 'Код уже занят.' },
    'Neteisingi apdovanojimai arba limitai.': {
      en: 'Invalid rewards or limits.',
      ru: 'Недопустимые награды или лимиты.',
    },
    'Kodas nebegalioja.': { en: 'Code has expired.', ru: 'Срок действия кода истёк.' },
    'Kodas nebegalioja arba limitas pasiektas.': {
      en: 'Code has expired or reached its limit.',
      ru: 'Код истёк или достиг лимита.',
    },
    'Sukurk kodą arba pasiektas limitas.': {
      en: 'Create a code first, or the limit has been reached.',
      ru: 'Создай код, либо лимит уже достигнут.',
    },
    'Atlygis jau atsiimtas.': { en: 'Reward already claimed.', ru: 'Награда уже получена.' },
    'Atlygio gauti nepavyko.': { en: 'Unable to claim the reward.', ru: 'Не удалось получить награду.' },
    'Atlikta.': { en: 'Done.', ru: 'Готово.' },
    'Kodas nukopijuotas.': { en: 'Code copied.', ru: 'Код скопирован.' },
    'Pažymėk ir nukopijuok kodą rankiniu būdu.': {
      en: 'Select and copy the code manually.',
      ru: 'Выдели и скопируй код вручную.',
    },
    'Tavo pakvietimo dovana atsiimta.': {
      en: 'Your referral reward has been claimed.',
      ru: 'Награда за приглашение получена.',
    },
    'Imituotas naujas žaidėjas.': { en: 'New player simulated.', ru: 'Новый игрок смоделирован.' },
    'Pridėta 2 500 ◆.': { en: 'Added 2 500 ◆.', ru: 'Добавлено 2 500 ◆.' },
    'Pasiimti krūvą': { en: 'Pick up the pile', ru: 'Забрать стопку' },
    'Pakvietimo kodas skirtas naujam žaidėjui prieš pirmą partiją.': {
      en: 'Referral codes are for new players before their first match.',
      ru: 'Коды приглашения предназначены для новичков до первого матча.',
    },
    'Pasiekta balanso riba.': { en: 'Balance limit reached.', ru: 'Достигнут лимит баланса.' },
    'Kodas jau naudojamas arba jau turi savo kodą.': {
      en: 'Code already taken or you already have a code.',
      ru: 'Код уже занят или у тебя уже есть свой код.',
    },
    'Prieiga negalima.': { en: 'Access denied.', ru: 'Доступ запрещён.' },
    'Per daug bandymų.': { en: 'Too many attempts.', ru: 'Слишком много попыток.' },
    'Užbaik visas mokymo užduotis.': {
      en: 'Complete all tutorial tasks.',
      ru: 'Выполни все учебные задания.',
    },
    'Neleistinas veiksmas.': { en: 'Invalid action.', ru: 'Недопустимое действие.' },
  });
  Object.assign(translations, {
    'Trumpai sužinok, kaip veikia KARMA, o tada galėsi viską išbandyti pats.': {
      en: 'Learn the basics of KARMA, then try a few moves.',
      ru: 'Узнай правила KARMA и попробуй сделать несколько ходов.',
    },
    TIKSLAS: {
      en: 'GOAL',
      ru: 'ЦЕЛЬ',
    },
    'Atsikratyk visų savo kortų greičiau už kitus žaidėjus.': {
      en: 'Be the first to get rid of all your cards.',
      ru: 'Избавься от всех карт раньше соперников.',
    },
    'KAIP MESTI KORTĄ': {
      en: 'PLAYING A CARD',
      ru: 'КАК СДЕЛАТЬ ХОД',
    },
    'Pasirink kortą savo rankoje ir spausk „Mesti kortą“. Gali mesti tokios pačios arba didesnės vertės kortą.':
      {
        en: 'Select a card in your hand and tap Play card. Play an equal or higher rank.',
        ru: 'Выбери карту в руке и нажми «Сыграть карту». Карта должна быть того же достоинства или выше.',
      },
    'SVARBIAUSIOS SPECIALIOS KORTOS': {
      en: 'SPECIAL CARDS',
      ru: 'ОСОБЫЕ КАРТЫ',
    },
    '2 – pradeda vertes iš naujo. 3 – kitas žaidėjas pasiima krūvą ir praleidžia ėjimą. 10 – sudegina visą krūvą.':
      {
        en: '2 resets the rank. 3 makes the next player take the pile and skip a turn. 10 burns the pile.',
        ru: '2 сбрасывает ранг. После 3 следующий игрок забирает стопку и пропускает ход. 10 сжигает стопку.',
      },
    'JEI NETURI ĖJIMO': {
      en: 'NO LEGAL MOVE',
      ru: 'ЕСЛИ НЕЧЕМ ХОДИТЬ',
    },
    'Jeigu neturi tinkamos kortos, pasiimk visą krūvą.': {
      en: 'If you have no playable card, take the entire pile.',
      ru: 'Если подходящих карт нет, забери всю стопку.',
    },
    'ŽAIDIMO PABAIGA': {
      en: 'ENDGAME',
      ru: 'КОНЕЦ ИГРЫ',
    },
    'Kai baigiasi rankos ir kaladės kortos, žaidi stalo kortomis: pirmiausia atverstomis, paskui po vieną užversta aklai.':
      {
        en: 'Once your hand and the deck are empty, play your face-up table cards first, then your face-down cards one at a time.',
        ru: 'Когда в руке и колоде не останется карт, играй открытыми картами со стола, а затем закрытыми вслепую по одной.',
      },
    'Pradėti mokymą': {
      en: 'Start tutorial',
      ru: 'Начать обучение',
    },
    'Užbaik dvi paprastas arba žetonų partijas.': {
      en: 'Finish two casual or token matches.',
      ru: 'Заверши два обычных матча или матча на фишки.',
    },
    'KORTOS DALINAMOS…': {
      en: 'DEALING…',
      ru: 'РАЗДАЧА КАРТ…',
    },
    'Kortos dar dalinamos. Palauk, kol prasidės ėjimas.': {
      en: 'Cards are being dealt. Wait for the turn to start.',
      ru: 'Идёт раздача. Дождись начала хода.',
    },
    'Nustatymai galios iki puslapio uždarymo.': {
      en: 'Settings will last until you close this page.',
      ru: 'Настройки сохранятся до закрытия страницы.',
    },
    'Palikti partiją?': {
      en: 'Leave this match?',
      ru: 'Выйти из матча?',
    },
    'Palikti partiją': {
      en: 'Leave match',
      ru: 'Выйти из матча',
    },
    'Grįžti į žaidimą': {
      en: 'Return to game',
      ru: 'Вернуться в игру',
    },
    'Pasitraukimas bus įskaitytas į RANKED rezultatą.': {
      en: 'Leaving counts towards your Ranked result.',
      ru: 'Выход повлияет на твой рейтинг.',
    },
    'Išėjęs prarasi įnašą ir negausi XP.': {
      en: 'If you leave, you lose your entry and earn no XP.',
      ru: 'При выходе ты потеряешь взнос и не получишь опыт.',
    },
    'Išėjęs negausi šios partijos XP.': {
      en: 'If you leave, you earn no XP for this match.',
      ru: 'При выходе ты не получишь опыт за этот матч.',
    },
    'Laukiama likusių RANKED žaidėjų…': {
      en: 'Waiting for the other Ranked players…',
      ru: 'Ожидание остальных игроков рейтингового матча…',
    },
    'Peržiūra jau panaudota.': {
      en: 'This reveal was already used.',
      ru: 'Этот просмотр уже использован.',
    },
    'Įrašyk tinkamą įnašą': {
      en: 'Enter a valid amount',
      ru: 'Введи допустимую сумму',
    },
    'Ryšys nutrūko. Atkuriama partija…': {
      en: 'Connection lost. Rejoining the match…',
      ru: 'Связь прервалась. Возвращаемся в матч…',
    },
    'Partija atkurta': {
      en: 'Reconnected to the match',
      ru: 'Соединение с матчем восстановлено',
    },
    'Automatiškai atkurti nepavyko. Bandyk prisijungti iš naujo.': {
      en: 'Could not reconnect automatically. Try rejoining.',
      ru: 'Автоматически подключиться не удалось. Попробуй войти снова.',
    },
    'Pirmoji pergalė': {
      en: 'First victory',
      ru: 'Первая победа',
    },
    'Partijos rezultatas išsaugomas…': {
      en: 'Saving match result…',
      ru: 'Сохранение результата…',
    },
  });
  Object.assign(translations, {
    'Pasirink kortą arba stumk ją aukštyn ant stalo.': {
      en: 'Tap a card or drag it up onto the table.',
      ru: 'Выбери карту или сдвинь её вверх на стол.',
    },
    'Kaip žaisti': { en: 'How to play', ru: 'Как играть' },
    'KORTOS JUDA…': { en: 'MOVING CARDS…', ru: 'ХОД…' },
    'Animacijos laikinai sustabdo 10 sekundžių laikmatį.': {
      en: 'Animations pause the 10-second timer in local games.',
      ru: 'В локальной игре анимации приостанавливают таймер на 10 секунд.',
    },
    'Nustatymai taikomi naujam žaidimui. Taikoma žaidžiant prieš kompiuterinius varžovus.': {
      en: 'These rules apply to your next game against the computer.',
      ru: 'Эти правила применяются в следующей игре против компьютера.',
    },
    'Atnaujinama pagal įrenginio vietinę kalendorinę dieną. Svečio progresas saugomas naršyklėje.': {
      en: 'Resets at local midnight. Guest progress is saved in this browser.',
      ru: 'Обновление в полночь по местному времени. Прогресс гостя хранится в браузере.',
    },
    'Atnaujinama pagal UTC dieną. Progresas ir atlygiai saugomi serveryje.': {
      en: 'Resets at midnight UTC. Progress and rewards are saved on the server.',
      ru: 'Обновление в полночь по UTC. Прогресс и награды сохраняются на сервере.',
    },
    'BENDRAS RP': { en: 'LIFETIME RP', ru: 'ОБЩИЕ RP' },
    'Laukia prisijungimo': { en: 'Waiting to connect', ru: 'Ожидание подключения' },
    '🏅 Ranked sezonai': { en: '🏅 Ranked seasons', ru: '🏅 Рейтинговые сезоны' },
    '🏆 Pasaulinis reitingas · TOP 100': {
      en: '🏆 Global leaderboard · TOP 100',
      ru: '🏆 Мировой рейтинг · ТОП 100',
    },
    '◆ RANKED varžovo paieška': { en: '◆ Ranked matchmaking', ru: '◆ Поиск рейтингового матча' },
    'RANKED žaidėjai': { en: 'Ranked players', ru: 'Игроков в матче' },
    'Pasiruošęs ieškoti varžovų.': { en: 'Ready to find opponents.', ru: 'Можно начать поиск соперников.' },
    'Paieška atšaukta.': { en: 'Search cancelled.', ru: 'Поиск отменён.' },
    'Paieška nepradėta.': { en: 'Search has not started.', ru: 'Поиск не начался.' },
    'Žaidėjai rasti! Jungiamasi į partiją…': {
      en: 'Match found! Joining…',
      ru: 'Матч найден! Подключаемся…',
    },
    'PRIEŠ KOMPIUTERĮ · PASKYRA': { en: 'VS COMPUTER · ACCOUNT', ru: 'ПРОТИВ БОТОВ · АККАУНТ' },
    'KOMPIUTERIS · PASKYRA': { en: 'VS COMPUTER · ACCOUNT', ru: 'ПРОТИВ БОТОВ · АККАУНТ' },
    'Siūlyti revanšą': { en: 'Offer a rematch', ru: 'Предложить реванш' },
    'Laukiama žaidėjų': { en: 'Waiting for players', ru: 'Ожидание игроков' },
    'Žaidimas baigtas': { en: 'Match over', ru: 'Игра завершена' },
    'Rinkis kortą arba pasiimk krūvą savo noru.': {
      en: 'Choose a card or pick up the pile.',
      ru: 'Выбери карту или забери стопку.',
    },
    'Pasirink vieną užverstą kortą.': { en: 'Choose one face-down card.', ru: 'Выбери одну закрытую карту.' },
    'Atšaukti paiešką': { en: 'Cancel search', ru: 'Отменить поиск' },
    'Gauta patirties': { en: 'XP earned', ru: 'Получено опыта' },
    'Žetonų pokytis': { en: 'Token change', ru: 'Изменение баланса' },
    'Ieškoti kitos RANKED partijos': { en: 'Find another Ranked match', ru: 'Найти другой рейтинговый матч' },
  });
  const keys = Object.keys(translations)
    .filter(
      (k) =>
        k.length >= 5 &&
        ![
          'Gali',
          'žaidėjas',
          'žaidėjų',
          'žaidėjais',
          'Žaidimas',
          'korta',
          'kortų',
          'vieta',
          'lygio',
          'lygis',
        ].includes(k),
    )
    .sort((a, b) => b.length - a.length);
  let pattern = null;
  try {
    pattern = new RegExp(keys.map(escaped).join('|'), 'g');
  } catch (e) {
    console.warn('KARMA i18n pattern fallback', e);
  }
  const replaced = (original, lang) => {
    if (lang === 'lt' || !original || !/[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž]/.test(original)) return original;
    const trim = original.trim();
    if (!trim) return original;
    const dynamic = [
      [
        /^Ieškoma (\d) žaidėjų partijos…$/u,
        (n) => (lang === 'en' ? `Finding a ${n}-player match…` : `Поиск матча на ${n} игроков…`),
      ],
      [/^ŽAIDŽIA (.+)$/u, (n) => (lang === 'en' ? `${n} TO PLAY` : `ХОДИТ ${n}`)],
      [/^(\d+) VIETA$/u, (n) => (lang === 'en' ? `PLACE ${n}` : `${n} МЕСТО`)],
      [
        /^Tavo progresas: (\d+)\/5 partijų · (\d+)\/3 varžovų$/u,
        (n, m) =>
          lang === 'en'
            ? `Your progress: ${n}/5 matches · ${m}/3 opponents`
            : `Твой прогресс: ${n}/5 матчей · ${m}/3 соперников`,
      ],
      [
        /^Pasirink vienodą įnašą visiems (\d+) žaidėjams \(kiti – botai\)\.$/u,
        (n) =>
          lang === 'en'
            ? `Choose the same entry fee for all ${n} players (the others are bots).`
            : `Выбери одинаковый взнос для всех ${n} игроков (остальные — боты).`,
      ],
      [
        /^Krūva · (\d+) · spausk peržiūrai$/u,
        (n) => (lang === 'en' ? `Pile · ${n} · tap to view` : `Стопка · ${n} · нажми для просмотра`),
      ],
      [/^Krūva · (\d+)$/u, (n) => (lang === 'en' ? `Pile · ${n}` : `Стопка · ${n}`)],
      [
        /^(.+)! · (\d+) kortų krūvoje$/u,
        (name, n) =>
          lang === 'en'
            ? `${translations[name + '!']?.en || name + '!'} · ${n} cards in pile`
            : `${translations[name + '!']?.ru || name + '!'} · ${n} ${Number(n) % 10 === 1 && Number(n) % 100 !== 11 ? 'карта' : Number(n) % 10 >= 2 && Number(n) % 10 <= 4 && (Number(n) % 100 < 12 || Number(n) % 100 > 14) ? 'карты' : 'карт'} в стопке`,
      ],
      [
        /^Prizų fondas \((\d+) × ([\d\s]+)\)$/u,
        (n, stake) => (lang === 'en' ? `Prize pool (${n} × ${stake})` : `Призовой фонд (${n} × ${stake})`),
      ],
      [
        /^Min\. (\d+) ◆ · daugiausia ([\d\s]+) ◆$/u,
        (n, max) => (lang === 'en' ? `Min. ${n} ◆ · max. ${max} ◆` : `Мин. ${n} ◆ · макс. ${max} ◆`),
      ],
      [/^(\d+) rankoje$/u, (n) => (lang === 'en' ? `${n} in hand` : `${n} на руках`)],
      [
        /^([🥇🥈🥉]|4\.)\s+(\d+) vieta$/u,
        (symbol, n) =>
          lang === 'en'
            ? `${symbol} ${n}${n === '1' ? 'st' : n === '2' ? 'nd' : n === '3' ? 'rd' : 'th'} place`
            : `${symbol} ${n}-е место`,
      ],
      [
        /^(\d+) vieta$/u,
        (n) =>
          lang === 'en'
            ? `${n}${n === '1' ? 'st' : n === '2' ? 'nd' : n === '3' ? 'rd' : 'th'} place`
            : `${n}-е место`,
      ],
      [
        /^Partija su (\d+) žaidėjais · (dėl žetonų|paprasta)$/u,
        (n, mode) =>
          lang === 'en'
            ? `Match with ${n} players · ${mode === 'paprasta' ? 'casual' : 'for tokens'}`
            : `Матч с ${n} игроками · ${mode === 'paprasta' ? 'обычная' : 'на жетоны'}`,
      ],
      [
        /^(\d+) vieta · rezultatai$/u,
        (n) =>
          lang === 'en'
            ? `${n}${n === '1' ? 'st' : n === '2' ? 'nd' : n === '3' ? 'rd' : 'th'} place · results`
            : `${n}-е место · результаты`,
      ],
      [
        /^(\d+) \/(\d+) atsiimta$/u,
        (n, m) => (lang === 'en' ? `${n} / ${m} claimed` : `${n} / ${m} получено`),
      ],
      [/^(\d+) \/(\d+) atlikta$/u, (n, m) => (lang === 'en' ? `${n} / ${m} done` : `${n} / ${m} выполнено`)],
      [/^(\d+) sąraše$/u, (n) => (lang === 'en' ? `${n} saved` : `${n} в списке`)],
      [/^(\d+) rankoje$/u, (n) => (lang === 'en' ? `${n} in hand` : `${n} в руке`)],
      [
        /^(\d+) kortų · pasirink paspausdamas$/u,
        (n) => (lang === 'en' ? `${n} cards · tap to select` : `${n} карт · нажми для выбора`),
      ],
      [/^TAVO RANKA · (\d+)$/u, (n) => (lang === 'en' ? `YOUR HAND · ${n}` : `ТВОИ КАРТЫ · ${n}`)],
      [/^Kaladė · (\d+)$/u, (n) => (lang === 'en' ? `Deck · ${n}` : `Колода · ${n}`)],
      [/^Krūva · (\d+)$/u, (n) => (lang === 'en' ? `Pile · ${n}` : `Стопка · ${n}`)],
      [
        /^(\d+) LYGIS · (.+)$/u,
        (n, title) =>
          lang === 'en'
            ? `LEVEL ${n} · ${translations[title]?.en || title}`
            : `УРОВЕНЬ ${n} · ${translations[title]?.ru || title}`,
      ],
    ];
    for (const [regex, formatter] of dynamic) {
      const mt = trim.match(regex);
      if (mt) {
        return original.replace(trim, formatter(...mt.slice(1)));
      }
    }

    let val = translations[trim]?.[lang];
    if (!val) {
      val = trim;
      if (pattern) val = val.replace(pattern, (m) => translations[m]?.[lang] || m);
      val = val.replace(/\b(Iki|До) (\d+) (lygio|уровня)\b/g, (_, a, n) =>
        lang === 'en' ? `To level ${n}` : `До уровня ${n}`,
      );
      val = val.replace(/(\d+) (vieta) iš (\d+)/g, (_, r, w, t) =>
        lang === 'en' ? `Place ${r} of ${t}` : `Место ${r} из ${t}`,
      );
      val = val.replace(/(\d+) (vieta)\b/g, (_, n) => (lang === 'en' ? `Place ${n}` : `${n}-е место`));
      val = val.replace(/(\d+) (LYGIS)\b/g, (_, n) => (lang === 'en' ? `LEVEL ${n}` : `УРОВЕНЬ ${n}`));
      val = val.replace(/(\d+) (lygis|lygio)\b/g, (_, n) => (lang === 'en' ? `level ${n}` : `уровень ${n}`));
      val = val.replace(/(\d+) (kortų|карт)\b/g, (_, n) => (lang === 'en' ? `${n} cards` : `${n} карт`));
      val = val.replace(/(\d+) (žaidėjais|жeтонais)\b/g, (_, n) =>
        lang === 'en' ? `${n} players` : `${n} игроками`,
      );
      val = val.replace(/(\d+) (žaidėjų|игроков)\b/g, (_, n) =>
        lang === 'en' ? `${n} players` : `${n} игроков`,
      );
    }
    const leading = original.match(/^\s*/)?.[0] || '',
      trailing = original.match(/\s*$/)?.[0] || '';
    return leading + val + trailing;
  };
  function shouldSkip(node) {
    const parent = node.parentElement;
    if (!parent) return true;
    return Boolean(
      parent.closest(
        'script,style,noscript,textarea,[data-no-i18n],.karmaLanguagePicker,.karmaLanguageMenu,.playing .corner,.playing .lowcorner,.playing .centerSuit,.friendInfo b,.oppname,.onlinePlayerName,#miniName,#kaUserName,.publicRoomInfo strong,.onlinePlayerInfo strong',
      ),
    );
  }
  Object.assign(translations, {
    Pasiūlymai: { en: 'Offers', ru: 'Предложения' },
    Kortos: { en: 'Cards', ru: 'Карты' },
    Stalai: { en: 'Tables', ru: 'Столы' },
    Rėmeliai: { en: 'Frames', ru: 'Рамки' },
    Kolekcija: { en: 'Collection', ru: 'Коллекция' },
    Papildymas: { en: 'Top up', ru: 'Пополнение' },
    Dovanos: { en: 'Gifts', ru: 'Подарки' },
    Premijos: { en: 'Bonuses', ru: 'Бонусы' },
    Skrynios: { en: 'Cases', ru: 'Кейсы' },
    'Šiandien šioje kategorijoje pasiūlymų nėra.': {en: 'No offers in this category today.', ru: 'Сегодня в этой категории нет предложений.'},
    'Aktyvavimo kodai': { en: 'Redeem codes', ru: 'Коды активации' },
    'Dienos pasiūlymai': { en: 'Daily offers', ru: 'Предложения дня' },
    '−30% · Nauji pasiūlymai 00:00 UTC': {
      en: '−30% · New offers at 00:00 UTC',
      ru: '−30% · Новые предложения в 00:00 UTC',
    },
    'Visos prekės matomos kolekcijų skiltyse. Nuolaidos keičiasi kasdien pagal UTC.': {
      en: 'All items remain available in their categories. Discounts rotate daily in UTC.',
      ru: 'Все предметы доступны в категориях. Скидки меняются ежедневно по UTC.',
    },
    TITULAI: { en: 'TITLES', ru: 'ТИТУЛЫ' },
    'Mano kolekcija': { en: 'My collection', ru: 'Моя коллекция' },
    'Turimi daiktai ir titulai': { en: 'Owned items and titles', ru: 'Предметы и титулы' },
    'Be titulo': { en: 'No title', ru: 'Без титула' },
    'Penkios pergalės iš eilės': { en: 'Five wins in a row', ru: 'Пять побед подряд' },
    '25 pergalės': { en: '25 wins', ru: '25 побед' },
    'Nepakanka žetonų': { en: 'Not enough tokens', ru: 'Недостаточно жетонов' },
    'Pasiūlymas pasikeitė': { en: 'Offer has changed', ru: 'Предложение изменилось' },
    'Karūna ir aukso graviūra.': { en: 'Crown and gold engraving.', ru: 'Корона и золотая гравировка.' },
    'Mistinis kompasas ir ametistas.': {
      en: 'Mystic compass and amethyst.',
      ru: 'Мистический компас и аметист.',
    },
    'Bangų ir sidabro ornamentas.': { en: 'Wave and silver ornament.', ru: 'Волны и серебряный орнамент.' },
    'Saulės diskas ir vario linijos.': {
      en: 'Sun disc and copper lines.',
      ru: 'Солнечный диск и медные линии.',
    },
    'Sodrus vyno raudonumo aksomas.': { en: 'Rich wine-red velvet.', ru: 'Бордовый бархат.' },
    'Tamsus smaragdo paviršius.': { en: 'Dark emerald surface.', ru: 'Тёмно-изумрудная поверхность.' },
    'Dviejų atspalvių auksinis apvadas.': { en: 'Two-tone gold border.', ru: 'Двухцветная золотая рамка.' },
    'Šaltas kristalinis apvadas.': { en: 'Cool crystal border.', ru: 'Холодная кристальная рамка.' },
  });
  Object.assign(translations, {"Tamsus austas linas ir sidabro rombai.": {"en": "Dark woven linen and silver diamonds.", "ru": "Тёмный лён и серебряные ромбы."}, "Kobalto audinys ir geometrinė plieno graviūra.": {"en": "Cobalt cloth and geometric steel engraving.", "ru": "Кобальтовое сукно и геометрическая гравировка."}, "Vyno raudonumo aksomas ir karališkos lelijos.": {"en": "Wine-red velvet and royal lilies.", "ru": "Бордовый бархат и королевские лилии."}, "Smaragdinis audinys ir graviruoti lotoso žiedai.": {"en": "Emerald cloth and engraved lotus petals.", "ru": "Изумрудное сукно и гравированные лепестки лотоса."}, "Ledinis mėlynas paviršius ir kristalų ornamentai.": {"en": "Ice-blue surface and crystal ornaments.", "ru": "Ледяное голубое сукно и узоры кристаллов."}, "Juodas audinys, aukso inkrustacijos ir karūna.": {"en": "Black cloth, gold inlays and a crown.", "ru": "Чёрное сукно, золотые вставки и корона."}, "Žvaigždžių atlasas, orbitos ir violetinė migla.": {"en": "Star atlas, orbits and violet nebula.", "ru": "Звёздный атлас, орбиты и фиолетовая туманность."}, "Juokdario herbas, auksas ir karališka mozaika.": {"en": "Jester crest, gold and royal mosaic.", "ru": "Герб шута, золото и королевская мозаика."}, "Retumas": {"en": "Rarity", "ru": "Редкость"}, "Visi retumai": {"en": "All rarities", "ru": "Все редкости"}, "Šio retumo daiktų nėra.": {"en": "No items of this rarity.", "ru": "Нет предметов этой редкости."}, "Turima": {"en": "Owned", "ru": "В наличии"}, "Skino peržiūra": {"en": "Skin preview", "ru": "Предпросмотр оформления"}});
  function translateText(n) {
    if (shouldSkip(n)) return;
    const cur = n.nodeValue || '';
    let d = sourceForText.get(n);
    if (!d || cur !== d.last) {
      d = { source: cur, last: cur };
      sourceForText.set(n, d);
    }
    const next = replaced(d.source, lang);
    if (cur !== next) n.nodeValue = next;
    d.last = next;
  }
  const attributes = ['placeholder', 'title', 'aria-label'];
  function translateAttrs(el) {
    if (el.closest?.('[data-no-i18n],.karmaLanguagePicker,.karmaLanguageMenu')) return;
    let originals = sourceForAttr.get(el);
    if (!originals) {
      originals = {};
      sourceForAttr.set(el, originals);
    }
    for (const attr of attributes) {
      if (!el.hasAttribute(attr)) continue;
      const cur = el.getAttribute(attr);
      let d = originals[attr];
      if (!d || cur !== d.last) {
        d = { source: cur, last: cur };
        originals[attr] = d;
      }
      const next = replaced(d.source, lang);
      if (cur !== next) el.setAttribute(attr, next);
      d.last = next;
    }
  }
  function translateTree(root) {
    if (!root) return;
    if (root.nodeType === 3) {
      translateText(root);
      return;
    }
    if (root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;
    if (root.nodeType === 1) {
      translateAttrs(root);
      if (root.matches('[data-no-i18n],.karmaLanguagePicker,.karmaLanguageMenu')) return;
    }
    const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      if (n.nodeType === 3) translateText(n);
      else translateAttrs(n);
    }
  }
  Object.assign(translations, {
    'PASIRINK KARMA AVATARĄ': { en: 'CHOOSE A KARMA AVATAR', ru: 'ВЫБЕРИ АВАТАР KARMA' },
    'Užtemimo kortos': { en: 'Eclipse cards', ru: 'Карты затмения' },
    'Juodas mėnulis ir auksinis ornamentas.': {
      en: 'Black moon with gold ornament.',
      ru: 'Чёрная луна с золотым орнаментом.',
    },
    'Noktiurno kortos': { en: 'Nocturne cards', ru: 'Карты ноктюрна' },
    'Violetinė naktis ir pusmėnulis.': {
      en: 'Violet night and crescent.',
      ru: 'Фиолетовая ночь и полумесяц.',
    },
    'Žalčio kortos': { en: 'Serpent cards', ru: 'Карты змея' },
    'Smaragdinis žaltys su auksiniais raštais.': {
      en: 'Emerald serpent with gold patterns.',
      ru: 'Изумрудный змей с золотыми узорами.',
    },
    'Lotuso kortos': { en: 'Lotus cards', ru: 'Карты лотоса' },
    'Rausvas ornamentinis žiedas.': {
      en: 'Rose-colored ornamental flower.',
      ru: 'Розовый орнаментальный цветок.',
    },
    'Dangaus kortos': { en: 'Celestial cards', ru: 'Небесные карты' },
    'Mėlyna žvaigždžių kompozicija.': { en: 'Blue constellation design.', ru: 'Голубой звёздный орнамент.' },
  });
  Object.assign(translations, {
    KREDITAI: { en: 'CREDITS', ru: 'КРЕДИТЫ' },
    'KORTŲ KOLEKCIJA': { en: 'CARD COLLECTION', ru: 'КОЛЛЕКЦИЯ КАРТ' },
    'Peržiūrėti ir prisijungti prie atvirų partijų': {
      en: 'Browse open rooms and join a match',
      ru: 'Найти и войти в открытую комнату',
    },
    'ONLINE · KAMBARIAI': { en: 'ONLINE · ROOMS', ru: 'ОНЛАЙН · КОМНАТЫ' },
    'Pasirink laisvą kambarį. Sąrašas atnaujinamas automatiškai.': {
      en: 'Pick an open room. The list updates automatically.',
      ru: 'Выбери открытую комнату. Список обновляется автоматически.',
    },
    'Pradėti RANKED paiešką': { en: 'Start RANKED matchmaking', ru: 'Начать поиск RANKED' },
    '◆ Pradėti RANKED paiešką': { en: '◆ Start RANKED matchmaking', ru: '◆ Начать поиск RANKED' },
    'Pasirink žaidėjų skaičių. Serveris automatiškai ieško panašaus reitingo varžovų.': {
      en: 'Choose the match size. The server finds similarly rated opponents.',
      ru: 'Выбери число игроков. Сервер подберёт близких по рейтингу соперников.',
    },
    '2, 3 arba 4 žaidėjai': { en: '2, 3 or 4 players', ru: '2, 3 или 4 игрока' },
    'Ieškoma kambarių…': { en: 'Finding rooms…', ru: 'Поиск комнат…' },
    'Šiuo metu atvirų kambarių nėra. Gali sukurti pirmąjį!': {
      en: 'No open rooms yet. Create the first one!',
      ru: 'Открытых комнат пока нет. Создай первую!',
    },
  });
  Object.assign(translations, {
    '🎁 Kasdienės dovanos': { en: '🎁 Daily gifts', ru: '🎁 Ежедневные подарки' },
    '7 dienų ciklas': { en: '7-day cycle', ru: 'Цикл из 7 дней' },
    '▶ Nemokami apdovanojimai': { en: '▶ Free rewards', ru: '▶ Бесплатные награды' },
    'Žetonai ir kreditai': { en: 'Tokens and credits', ru: 'Жетоны и кредиты' },
  });
  Object.assign(translations, {
    'Kortos peržiūra': { en: 'Card preview', ru: 'Просмотр карты' },
    'Turimas skinas': { en: 'Owned skin', ru: 'Скин получен' },
  });
  const observer = new MutationObserver((records) => {
    observer.disconnect();
    try {
      for (const r of records) {
        if (r.type === 'characterData') {
          translateText(r.target);
        } else if (r.type === 'attributes') translateAttrs(r.target);
        else {
          for (const n of r.addedNodes) translateTree(n);
        }
      }
    } finally {
      listen();
    }
  });
  function listen() {
    observer.observe(document.body, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: attributes,
    });
  }
  function syncControl() {
    document.documentElement.lang = lang === 'lt' ? 'lt' : lang === 'en' ? 'en' : 'ru';
    const b = document.getElementById('karmaLanguageButton');
    if (b) {
      b.querySelector('.langValue').textContent = lang.toUpperCase();
      b.setAttribute('aria-expanded', String(!document.getElementById('karmaLanguageMenu').hidden));
    }
    document.querySelectorAll('[data-karma-language]').forEach((x) => {
      x.classList.toggle('active', x.dataset.karmaLanguage === lang);
      x.setAttribute('aria-pressed', String(x.dataset.karmaLanguage === lang));
    });
  }
  function apply() {
    observer.disconnect();
    try {
      translateTree(document.body);
      syncControl();
      document.title = 'Karma – The Card Game';
    } finally {
      listen();
    }
  }
  function setLang(next) {
    if (!languages.includes(next)) return;
    lang = next;
    try {
      localStorage.setItem(KEY, lang);
    } catch (_) {}
    window.dispatchEvent(new Event('karma-language-changed'));
    const m = document.getElementById('karmaLanguageMenu');
    if (m) m.hidden = true;
    apply();
  }
  function init() {
    const btn = document.getElementById('karmaLanguageButton'),
      menu = document.getElementById('karmaLanguageMenu');
    if (btn && menu) {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        menu.hidden = !menu.hidden;
        syncControl();
      });
      menu.addEventListener('click', (e) => {
        const b = e.target.closest('[data-karma-language]');
        if (b) setLang(b.dataset.karmaLanguage);
      });
      document.addEventListener('click', (e) => {
        if (!e.target.closest('.karmaLanguagePicker') && !menu.hidden) {
          menu.hidden = true;
          syncControl();
        }
      });
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && !menu.hidden) {
          menu.hidden = true;
          syncControl();
        }
      });
    }
    apply();
    window.KarmaI18n = {
      get language() {
        return lang;
      },
      setLanguage: setLang,
      translate: replaced,
    };
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
  else init();
})();
