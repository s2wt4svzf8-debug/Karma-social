      const live=el('div',null,'kmPreview kmPublic');
      const mock=el('details',null,'kmMock');
      const layouts=el('div',null,'kmPreview');
      mock.append(el('summary',tr('Maketai be reklamų','Layouts without ads','Макеты без рекламы')),layouts);
      const labels={
        rules:tr('Taisyklės','Rules','Правила'),
        about:tr('Apie Karmą','About KARMA','О KARMA'),
        strategy:tr('Taktika','Strategy','Тактика'),
        modes:tr('Režimai','Modes','Режимы'),
        'collection-guide':tr('Skrynios','Cases','Сундуки'),
        'ranked-guide':tr('Reitingas','Ranked','Рейтинг'),
        'rewards-guide':tr('Premijos','Rewards','Награды')
      };
      for(const path of Object.keys(pages)){
        const label=labels[path]||pages[path];
        live.append(guideLink(path,label));
        layouts.append(guideLink(path,label,'?preview=slot#preview-slot'));
      }
      box.append(el('b',tr('Vieši puslapiai','Public pages','Публичные страницы'),'kmPublicTitle'),
        live,el('small',tr('Reklamos priklauso nuo sutikimo ir pasiūlos. Nespausk savo reklamų.',
          'Ads depend on consent and availability. Do not click your own ads.',
          'Показ зависит от согласия и наличия рекламы. Не нажимай на свои объявления.')),mock);
